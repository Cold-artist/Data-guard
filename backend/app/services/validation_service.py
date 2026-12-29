from marshmallow import ValidationError

from app.engine.loader import DatasetLoadError, load_dataframe
from app.engine.validator import evaluate_rule
from app.extensions import db
from app.models.validation import QualityIssue, ValidationRule
from app.schemas.validation import _validate_rule_config
from app.services.dataset_service import _get_dataset_version, _get_owned_dataset
from app.services.notification_service import create_notification
from app.services.storage_service import StorageError, get_storage_backend
from app.utils.errors import ApiError


def _get_owned_rule(user_id: str, dataset_id: str, rule_id: str) -> ValidationRule:
    _get_owned_dataset(user_id, dataset_id)
    rule = ValidationRule.query.filter_by(id=rule_id, dataset_id=dataset_id).first()
    if rule is None:
        raise ApiError("Validation rule not found.", 404, "rule_not_found")
    return rule


def list_rules(user_id: str, dataset_id: str) -> list[dict]:
    _get_owned_dataset(user_id, dataset_id)
    rules = (
        ValidationRule.query.filter_by(dataset_id=dataset_id)
        .order_by(ValidationRule.created_at.desc())
        .all()
    )
    return [r.to_dict() for r in rules]


def create_rule(user_id: str, dataset_id: str, payload: dict) -> dict:
    _get_owned_dataset(user_id, dataset_id)
    rule = ValidationRule(
        dataset_id=dataset_id,
        name=(payload.get("name") or "").strip() or None,
        column_name=payload["column_name"].strip(),
        rule_type=payload["rule_type"],
        config_json=payload.get("config", {}),
        severity=payload.get("severity", "Medium"),
        is_active=bool(payload.get("is_active", True)),
    )
    db.session.add(rule)
    db.session.commit()
    return rule.to_dict()


def update_rule(user_id: str, dataset_id: str, rule_id: str, payload: dict) -> dict:
    rule = _get_owned_rule(user_id, dataset_id, rule_id)
    if "config" in payload:
        try:
            _validate_rule_config(rule.rule_type, payload["config"])
        except ValidationError as exc:
            raise ApiError("Invalid rule configuration.", 400, "validation_error", exc.messages) from exc
        rule.config_json = payload["config"]
    if "name" in payload:
        rule.name = (payload["name"] or "").strip() or None
    if "severity" in payload:
        rule.severity = payload["severity"]
    if "is_active" in payload:
        rule.is_active = bool(payload["is_active"])
    db.session.commit()
    return rule.to_dict()


def delete_rule(user_id: str, dataset_id: str, rule_id: str) -> None:
    rule = _get_owned_rule(user_id, dataset_id, rule_id)
    db.session.delete(rule)
    db.session.commit()


def run_validation(user_id: str, dataset_id: str, version_id: str | None = None) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)
    rules = ValidationRule.query.filter_by(dataset_id=dataset.id, is_active=True).all()

    if not rules:
        return {
            "dataset_id": dataset.id,
            "version_id": version.id,
            "total_rules": 0,
            "passed_count": 0,
            "failed_count": 0,
            "results": [],
        }

    storage = get_storage_backend()
    try:
        file_path = storage.resolve_path(version.storage_key)
        df = load_dataframe(file_path, version.file_format)
    except (StorageError, DatasetLoadError) as exc:
        raise ApiError(str(exc), 500, "validation_run_failed") from exc

    results = []
    passed_count = 0
    failed_count = 0

    for rule in rules:
        outcome = evaluate_rule(
            df=df,
            column_name=rule.column_name,
            rule_type=rule.rule_type,
            config=rule.config_json or {},
        )
        existing_open = QualityIssue.query.filter_by(
            dataset_id=dataset.id,
            version_id=version.id,
            rule_id=rule.id,
            category="rule_violation",
            status="Open",
        ).first()

        issue_dict = None
        if outcome["passed"]:
            passed_count += 1
            if existing_open is not None:
                existing_open.status = "Resolved"
        else:
            failed_count += 1
            title = rule.name or f"{rule.rule_type.replace('_', ' ').title()} check failed on '{rule.column_name}'"
            evidence = {
                "rule_type": rule.rule_type,
                "rule_config": rule.config_json or {},
                "checked_count": outcome["checked_count"],
                "failure_pct": outcome["failure_pct"],
                "sample_row_refs": outcome["sample_row_refs"],
                "missing_column": outcome.get("missing_column", False),
            }
            if existing_open is not None:
                existing_open.title = title
                existing_open.description = outcome["message"]
                existing_open.severity = rule.severity
                existing_open.affected_count = outcome["affected_count"]
                existing_open.sample_values_json = outcome["sample_values"]
                existing_open.evidence_json = evidence
                issue_obj = existing_open
            else:
                issue_obj = QualityIssue(
                    dataset_id=dataset.id,
                    version_id=version.id,
                    rule_id=rule.id,
                    column_name=rule.column_name,
                    category="rule_violation",
                    title=title,
                    description=outcome["message"],
                    severity=rule.severity,
                    status="Open",
                    affected_count=outcome["affected_count"],
                    sample_values_json=outcome["sample_values"],
                    evidence_json=evidence,
                )
                db.session.add(issue_obj)
            db.session.flush()
            issue_dict = issue_obj.to_dict()
            if rule.severity in ("Critical", "High") and existing_open is None:
                create_notification(
                    user_id=user_id,
                    dataset_id=dataset.id,
                    notif_type="critical_issue",
                    severity=rule.severity,
                    title=f"{rule.severity}: {title}",
                    message=outcome["message"],
                    link=f"/issues/{issue_obj.id}",
                )

        results.append(
            {
                "rule": rule.to_dict(),
                **outcome,
                "issue_id": issue_dict["id"] if issue_dict else None,
            }
        )

    db.session.commit()
    return {
        "dataset_id": dataset.id,
        "version_id": version.id,
        "total_rules": len(rules),
        "passed_count": passed_count,
        "failed_count": failed_count,
        "results": results,
    }


def get_validation_results(
    user_id: str,
    dataset_id: str,
    version_id: str | None = None,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)
    issues = (
        QualityIssue.query.filter_by(
            dataset_id=dataset.id,
            version_id=version.id,
            category="rule_violation",
        )
        .order_by(QualityIssue.detected_at.desc())
        .all()
    )
    return {
        "dataset_id": dataset.id,
        "version_id": version.id,
        "issues": [i.to_dict() for i in issues],
    }
