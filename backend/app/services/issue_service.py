from sqlalchemy import or_

from app.extensions import db
from app.models.dataset import Dataset
from app.models.monitoring import DriftAssessment
from app.models.validation import QualityIssue, ValidationRule
from app.utils.errors import ApiError


def _build_investigation_context(issue: QualityIssue) -> dict:
    """Build deterministic evidence-based root-cause context from stored records."""
    evidence = issue.evidence_json or {}
    rule_type = evidence.get("rule_type")

    if issue.category == "schema_change" or evidence.get("missing_column"):
        root_cause = "schema_change"
    elif rule_type == "not_null":
        root_cause = "missing_data"
    elif rule_type == "unique":
        root_cause = "duplicate_records"
    else:
        root_cause = "format_or_domain_violation"

    drift_signal = None
    if issue.column_name:
        latest_drift = (
            DriftAssessment.query.filter_by(dataset_id=issue.dataset_id)
            .order_by(DriftAssessment.created_at.desc())
            .first()
        )
        if latest_drift:
            for col_res in latest_drift.results_json or []:
                if col_res.get("column") == issue.column_name and col_res.get("status") in (
                    "Moderate Drift",
                    "Significant Drift",
                ):
                    drift_signal = {
                        "status": col_res.get("status"),
                        "psi": col_res.get("psi"),
                        "explanation": col_res.get("explanation"),
                        "assessed_at": latest_drift.created_at.isoformat()
                        if latest_drift.created_at
                        else None,
                    }
                    if root_cause == "format_or_domain_violation":
                        root_cause = "distribution_shift"
                    break

    related_query = QualityIssue.query.filter(
        QualityIssue.dataset_id == issue.dataset_id,
        QualityIssue.id != issue.id,
        QualityIssue.status.in_(["Open", "Investigating"]),
    )
    if issue.column_name:
        related_query = related_query.filter(QualityIssue.column_name == issue.column_name)
    related_failed_rules = [
        {"id": r.id, "title": r.title, "severity": r.severity, "category": r.category}
        for r in related_query.order_by(QualityIssue.detected_at.desc()).limit(5).all()
    ]

    failure_pct = evidence.get("failure_pct")
    magnitude = (
        f"{issue.affected_count} affected ({failure_pct}% of checked values)"
        if failure_pct is not None
        else f"{issue.affected_count} item(s) affected"
    )

    return {
        "root_cause_category": root_cause,
        "magnitude": magnitude,
        "related_failed_rules": related_failed_rules,
        "drift_signal": drift_signal,
    }


def _suggested_steps(issue: QualityIssue) -> list[str]:
    """Generate deterministic investigation steps from measurable issue attributes."""
    evidence = issue.evidence_json or {}
    rule_type = evidence.get("rule_type")
    steps = []

    if evidence.get("missing_column"):
        steps.append(
            f"Confirm whether column '{issue.column_name}' was renamed, dropped, or omitted in the upstream export."
        )
        steps.append("Update the validation rule or restore the expected column in the source pipeline.")
        return steps

    if rule_type == "not_null":
        steps.append(f"Inspect rows with missing/blank values in '{issue.column_name}' using the Dataset Preview.")
        steps.append("Determine whether nulls originate from optional fields or an upstream join/extraction failure.")
    elif rule_type == "unique":
        steps.append(f"Check whether duplicate values in '{issue.column_name}' represent repeated imports or valid many-to-one records.")
        steps.append("Verify deduplication or primary-key constraints at the source.")
    elif rule_type in ("min", "max", "range"):
        steps.append(f"Review the out-of-range sample values in '{issue.column_name}' against business thresholds.")
        steps.append("Check for unit mismatches, sign inversions, or sentinel values (e.g., -1, 99999).")
    elif rule_type == "regex":
        steps.append(f"Compare non-matching samples in '{issue.column_name}' for formatting drift or unexpected delimiters.")
    elif rule_type == "allowed_values":
        steps.append(f"Verify whether unexpected values in '{issue.column_name}' are legitimate new categories or typos/casing variants.")
    elif rule_type in ("data_type", "date_format"):
        steps.append(f"Inspect malformed samples in '{issue.column_name}' for locale differences or unescaped delimiters.")
    else:
        steps.append("Inspect sample affected records and compare with previous dataset versions.")

    steps.append("Update the issue status to 'Investigating' while reviewing, or 'Resolved' / 'Ignored' once confirmed.")
    return steps


def _get_owned_issue(user_id: str, issue_id: str) -> tuple[QualityIssue, Dataset]:
    row = (
        db.session.query(QualityIssue, Dataset)
        .join(Dataset, QualityIssue.dataset_id == Dataset.id)
        .filter(
            QualityIssue.id == issue_id,
            Dataset.user_id == user_id,
            Dataset.deleted_at.is_(None),
        )
        .first()
    )
    if row is None:
        raise ApiError("Issue not found.", 404, "issue_not_found")
    return row[0], row[1]


def list_issues(
    user_id: str,
    dataset_id: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    category: str | None = None,
    search: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[dict], int]:
    query = (
        db.session.query(QualityIssue, Dataset.name)
        .join(Dataset, QualityIssue.dataset_id == Dataset.id)
        .filter(
            Dataset.user_id == user_id,
            Dataset.deleted_at.is_(None),
        )
    )
    if dataset_id:
        query = query.filter(QualityIssue.dataset_id == dataset_id)
    if severity:
        query = query.filter(QualityIssue.severity == severity)
    if status:
        query = query.filter(QualityIssue.status == status)
    if category:
        query = query.filter(QualityIssue.category == category)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                QualityIssue.title.ilike(term),
                QualityIssue.description.ilike(term),
                QualityIssue.column_name.ilike(term),
            )
        )

    total = query.count()
    rows = (
        query.order_by(QualityIssue.detected_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    items = []
    for issue, dataset_name in rows:
        data = issue.to_dict()
        data["dataset_name"] = dataset_name
        items.append(data)
    return items, total


def get_issue_detail(user_id: str, issue_id: str) -> dict:
    issue, dataset = _get_owned_issue(user_id, issue_id)
    data = issue.to_dict()
    data["dataset_name"] = dataset.name
    data["suggested_steps"] = _suggested_steps(issue)
    data["investigation"] = _build_investigation_context(issue)
    if issue.rule_id:
        rule = db.session.get(ValidationRule, issue.rule_id)
        data["rule"] = rule.to_dict() if rule else None
    else:
        data["rule"] = None
    return data


def update_issue(
    user_id: str,
    issue_id: str,
    status: str | None = None,
    notes: str | None = None,
    notes_provided: bool = False,
) -> dict:
    issue, dataset = _get_owned_issue(user_id, issue_id)
    if status is not None:
        issue.status = status
    if notes_provided:
        issue.notes = notes.strip() if isinstance(notes, str) and notes.strip() else None
    db.session.commit()
    return get_issue_detail(user_id, issue.id)
