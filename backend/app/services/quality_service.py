from app.engine.loader import DatasetLoadError, load_dataframe
from app.engine.scorer import score_dataframe
from app.extensions import db
from app.models.profile import DatasetColumn
from app.models.quality import QualityAssessment
from app.services.dataset_service import _get_dataset_version, _get_owned_dataset
from app.services.notification_service import create_notification
from app.services.storage_service import StorageError, get_storage_backend
from app.utils.errors import ApiError


def _load_stored_column_weights(version_id: str) -> dict[str, float]:
    rows = DatasetColumn.query.filter_by(version_id=version_id).all()
    return {row.name: float(row.importance_weight) for row in rows}


def _persist_column_weights(version_id: str, column_weights: dict[str, float]) -> int:
    rows = DatasetColumn.query.filter_by(version_id=version_id).all()
    updated = 0
    for row in rows:
        if row.name in column_weights:
            row.importance_weight = float(column_weights[row.name])
            updated += 1
    if updated > 0:
        db.session.commit()
    return updated


def run_quality_assessment(
    user_id: str,
    dataset_id: str,
    version_id: str | None = None,
    weights: dict[str, float] | None = None,
    max_age_days: int = 90,
    timeliness_column: str | None = None,
    column_weights: dict[str, float] | None = None,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)
    storage = get_storage_backend()

    try:
        file_path = storage.resolve_path(version.storage_key)
        df = load_dataframe(file_path, version.file_format)
    except (StorageError, DatasetLoadError) as exc:
        raise ApiError(str(exc), 500, "scoring_failed") from exc

    effective_col_weights = _load_stored_column_weights(version.id)
    if column_weights:
        for col_name, weight in column_weights.items():
            effective_col_weights[str(col_name)] = float(weight)
        _persist_column_weights(version.id, column_weights)

    try:
        result = score_dataframe(
            df,
            dimension_weights=weights,
            column_weights=effective_col_weights,
            max_age_days=max_age_days,
            timeliness_column=timeliness_column,
        )
    except ValueError as exc:
        raise ApiError(str(exc), 400, "invalid_weights") from exc

    assessment = QualityAssessment(
        dataset_id=dataset.id,
        version_id=version.id,
        overall_score=result["overall_score"],
        classification=result["classification"],
        available_dimensions_count=result["available_dimensions_count"],
        dimension_scores_json=result["dimensions"],
        weights_json=result["weights"],
        config_json={
            **result["config"],
            "column_weights": effective_col_weights,
        },
    )
    db.session.add(assessment)
    if assessment.overall_score < 60.0:
        create_notification(
            user_id=user_id,
            dataset_id=dataset.id,
            notif_type="quality_drop",
            severity="High",
            title=f"Poor quality score on {dataset.name} ({assessment.overall_score:.1f})",
            message=f"Assessment scored {assessment.overall_score:.1f}/100 ({assessment.classification}).",
            link=f"/quality?datasetId={dataset.id}",
        )
    db.session.commit()

    return {
        "computed": True,
        "assessment": assessment.to_dict(),
        "history": _fetch_history(dataset.id, version.id),
    }


def _fetch_history(dataset_id: str, version_id: str) -> list[dict]:
    records = (
        QualityAssessment.query.filter_by(dataset_id=dataset_id, version_id=version_id)
        .order_by(QualityAssessment.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": r.id,
            "overall_score": r.overall_score,
            "classification": r.classification,
            "available_dimensions_count": r.available_dimensions_count,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]


def get_quality_summary(
    user_id: str,
    dataset_id: str,
    version_id: str | None = None,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)

    latest = (
        QualityAssessment.query.filter_by(dataset_id=dataset.id, version_id=version.id)
        .order_by(QualityAssessment.created_at.desc())
        .first()
    )
    column_weights = _load_stored_column_weights(version.id)
    if latest is None:
        return {
            "computed": False,
            "dataset_id": dataset.id,
            "version_id": version.id,
            "assessment": None,
            "history": [],
            "column_weights": column_weights,
        }

    return {
        "computed": True,
        "assessment": latest.to_dict(),
        "history": _fetch_history(dataset.id, version.id),
        "column_weights": column_weights,
    }


def update_column_weights(
    user_id: str,
    dataset_id: str,
    column_weights: dict[str, float],
    version_id: str | None = None,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)
    updated_count = _persist_column_weights(version.id, column_weights)
    return {
        "version_id": version.id,
        "updated_count": updated_count,
        "column_weights": _load_stored_column_weights(version.id),
    }
