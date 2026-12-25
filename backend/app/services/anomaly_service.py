from sqlalchemy import func

from app.engine.anomalies import detect_statistical_anomalies
from app.engine.loader import DatasetLoadError, load_dataframe
from app.extensions import db
from app.models.anomaly import AnomalyResult
from app.models.dataset import Dataset
from app.models.feedback import AnomalyFeedback
from app.services.dataset_service import _get_dataset_version, _get_owned_dataset
from app.services.storage_service import StorageError, get_storage_backend
from app.utils.errors import ApiError


def _compute_summary(dataset_id: str, version_id: str, user_id: str | None = None) -> dict:
    base = AnomalyResult.query.filter_by(dataset_id=dataset_id, version_id=version_id)
    total = base.count()

    by_method = {
        method: count
        for method, count in db.session.query(AnomalyResult.method, func.count(AnomalyResult.id))
        .filter_by(dataset_id=dataset_id, version_id=version_id)
        .group_by(AnomalyResult.method)
        .all()
    }
    by_severity = {
        sev: count
        for sev, count in db.session.query(AnomalyResult.severity, func.count(AnomalyResult.id))
        .filter_by(dataset_id=dataset_id, version_id=version_id)
        .group_by(AnomalyResult.severity)
        .all()
    }
    by_column = [
        {"column": col, "count": count}
        for col, count in db.session.query(AnomalyResult.column_name, func.count(AnomalyResult.id))
        .filter_by(dataset_id=dataset_id, version_id=version_id)
        .group_by(AnomalyResult.column_name)
        .order_by(func.count(AnomalyResult.id).desc())
        .limit(15)
        .all()
    ]

    feedback_counts = {
        "true_positive": 0,
        "false_positive": 0,
        "needs_investigation": 0,
    }
    if user_id:
        rows = (
            db.session.query(AnomalyFeedback.label, func.count(AnomalyFeedback.id))
            .join(AnomalyResult, AnomalyFeedback.anomaly_id == AnomalyResult.id)
            .filter(
                AnomalyResult.dataset_id == dataset_id,
                AnomalyResult.version_id == version_id,
                AnomalyFeedback.user_id == user_id,
            )
            .group_by(AnomalyFeedback.label)
            .all()
        )
        for lbl, cnt in rows:
            feedback_counts[lbl] = int(cnt)
    reviewed = feedback_counts["true_positive"] + feedback_counts["false_positive"]
    unreviewed = max(0, total - sum(feedback_counts.values()))
    fp_rate = round((feedback_counts["false_positive"] / reviewed) * 100.0, 1) if reviewed > 0 else None

    return {
        "total": total,
        "by_method": by_method,
        "by_severity": by_severity,
        "by_column": by_column,
        "feedback_summary": {
            **feedback_counts,
            "unreviewed": unreviewed,
            "false_positive_rate": fp_rate,
        },
    }


def run_anomalies(
    user_id: str,
    dataset_id: str,
    version_id: str | None = None,
    methods: list[str] | None = None,
    iqr_multiplier: float = 1.5,
    z_threshold: float = 3.0,
    contamination: float = 0.05,
    include_categorical_features: bool = False,
    rare_threshold: float = 0.02,
    columns: list[str] | None = None,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)
    storage = get_storage_backend()

    try:
        file_path = storage.resolve_path(version.storage_key)
        df = load_dataframe(file_path, version.file_format)
    except (StorageError, DatasetLoadError) as exc:
        raise ApiError(str(exc), 500, "anomaly_detection_failed") from exc

    result = detect_statistical_anomalies(
        df=df,
        methods=methods,
        iqr_multiplier=iqr_multiplier,
        z_threshold=z_threshold,
        contamination=contamination,
        include_categorical_features=include_categorical_features,
        rare_threshold=rare_threshold,
        columns=columns,
    )

    # Replace previous results for the re-run methods cleanly so tuned thresholds don't duplicate
    AnomalyResult.query.filter(
        AnomalyResult.dataset_id == dataset.id,
        AnomalyResult.version_id == version.id,
        AnomalyResult.method.in_(result["methods"]),
    ).delete(synchronize_session=False)

    for item in result["anomalies"]:
        db.session.add(
            AnomalyResult(
                dataset_id=dataset.id,
                version_id=version.id,
                method=item["method"],
                params_json=item["params"],
                row_ref=item["row_ref"],
                column_name=item["column_name"],
                detected_value=item["detected_value"],
                score=item["score"],
                severity=item["severity"],
                is_rule_violation=False,
                explanation=item["explanation"],
                evidence_json=item["evidence"],
            )
        )
    db.session.commit()

    return {
        "dataset_id": dataset.id,
        "version_id": version.id,
        "methods": result["methods"],
        "evaluated_columns": result["evaluated_columns"],
        "skipped": result["skipped"],
        "detected_count": len(result["anomalies"]),
        "ml_diagnostics": result.get("ml_diagnostics"),
        "summary": _compute_summary(dataset.id, version.id),
    }


def list_anomalies(
    user_id: str,
    dataset_id: str,
    version_id: str | None = None,
    method: str | None = None,
    severity: str | None = None,
    column_name: str | None = None,
    page: int = 1,
    per_page: int = 25,
) -> tuple[list[dict], int, dict]:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)

    query = AnomalyResult.query.filter_by(dataset_id=dataset.id, version_id=version.id)
    if method:
        query = query.filter_by(method=method)
    if severity:
        query = query.filter_by(severity=severity)
    if column_name:
        query = query.filter_by(column_name=column_name)

    total = query.count()
    items = (
        query.order_by(AnomalyResult.score.desc().nullslast(), AnomalyResult.detected_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    anomaly_ids = [i.id for i in items]
    fb_map = {}
    if anomaly_ids:
        for fb in AnomalyFeedback.query.filter(
            AnomalyFeedback.anomaly_id.in_(anomaly_ids),
            AnomalyFeedback.user_id == user_id,
        ).all():
            fb_map[fb.anomaly_id] = fb.to_dict()

    serialized = []
    for i in items:
        d = i.to_dict()
        d["feedback"] = fb_map.get(i.id)
        serialized.append(d)

    summary = _compute_summary(dataset.id, version.id, user_id=user_id)
    return serialized, total, summary


def submit_anomaly_feedback(
    user_id: str,
    anomaly_id: str,
    label: str,
    comment: str | None = None,
) -> dict:
    row = (
        db.session.query(AnomalyResult, Dataset)
        .join(Dataset, AnomalyResult.dataset_id == Dataset.id)
        .filter(
            AnomalyResult.id == anomaly_id,
            Dataset.user_id == user_id,
            Dataset.deleted_at.is_(None),
        )
        .first()
    )
    if row is None:
        raise ApiError("Anomaly record not found.", 404, "anomaly_not_found")

    fb = AnomalyFeedback.query.filter_by(anomaly_id=anomaly_id, user_id=user_id).first()
    clean_comment = comment.strip() if isinstance(comment, str) and comment.strip() else None
    if fb is None:
        fb = AnomalyFeedback(
            anomaly_id=anomaly_id,
            user_id=user_id,
            label=label,
            comment=clean_comment,
        )
        db.session.add(fb)
    else:
        fb.label = label
        if comment is not None:
            fb.comment = clean_comment
    db.session.commit()
    return fb.to_dict()
