from datetime import datetime, timezone

from app.engine.loader import DatasetLoadError, load_dataframe
from app.engine.profiler import profile_dataframe
from app.extensions import db
from app.models.profile import DatasetColumn, DatasetProfile
from app.services.dataset_service import _get_dataset_version, _get_owned_dataset
from app.services.storage_service import StorageError, get_storage_backend
from app.utils.errors import ApiError


def _serialize_profile(profile: DatasetProfile, columns: list[DatasetColumn]) -> dict:
    return {
        "computed": True,
        "overview": profile.to_dict(),
        "columns": [col.to_dict() for col in columns],
    }


def run_profile(
    user_id: str,
    dataset_id: str,
    version_id: str | None = None,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)
    storage = get_storage_backend()

    try:
        file_path = storage.resolve_path(version.storage_key)
        df = load_dataframe(file_path, version.file_format)
    except (StorageError, DatasetLoadError) as exc:
        raise ApiError(str(exc), 500, "profiling_failed") from exc

    result = profile_dataframe(df)
    ov = result["overview"]
    now = datetime.now(timezone.utc)

    # Preserve any previously configured column importance weights on re-run
    existing_weights = {
        col.name: col.importance_weight
        for col in DatasetColumn.query.filter_by(version_id=version.id).all()
    }

    profile = DatasetProfile.query.filter_by(version_id=version.id).first()
    if profile is None:
        profile = DatasetProfile(dataset_id=dataset.id, version_id=version.id)
        db.session.add(profile)

    profile.row_count = ov["row_count"]
    profile.col_count = ov["col_count"]
    profile.memory_bytes = ov["memory_bytes"]
    profile.duplicate_row_count = ov["duplicate_row_count"]
    profile.duplicate_row_pct = ov["duplicate_row_pct"]
    profile.total_cells = ov["total_cells"]
    profile.missing_cell_count = ov["missing_cell_count"]
    profile.missing_cell_pct = ov["missing_cell_pct"]
    profile.type_breakdown_json = ov["type_breakdown"]
    profile.computed_at = now

    DatasetColumn.query.filter_by(version_id=version.id).delete()
    db.session.flush()

    col_records: list[DatasetColumn] = []
    for col_data in result["columns"]:
        record = DatasetColumn(
            version_id=version.id,
            name=col_data["name"],
            position=col_data["position"],
            inferred_type=col_data["inferred_type"],
            non_null_count=col_data["non_null_count"],
            missing_count=col_data["missing_count"],
            missing_pct=col_data["missing_pct"],
            unique_count=col_data["unique_count"],
            cardinality_ratio=col_data["cardinality_ratio"],
            completeness_pct=col_data["completeness_pct"],
            uniqueness_pct=col_data["uniqueness_pct"],
            stats_json=col_data["stats"],
            importance_weight=existing_weights.get(col_data["name"], 1.0),
        )
        db.session.add(record)
        col_records.append(record)

    db.session.commit()
    return _serialize_profile(profile, col_records)


def get_profile(
    user_id: str,
    dataset_id: str,
    version_id: str | None = None,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)

    profile = DatasetProfile.query.filter_by(version_id=version.id).first()
    if profile is None:
        return {
            "computed": False,
            "dataset_id": dataset.id,
            "version_id": version.id,
            "overview": None,
            "columns": [],
        }

    columns = (
        DatasetColumn.query.filter_by(version_id=version.id)
        .order_by(DatasetColumn.position.asc())
        .all()
    )
    return _serialize_profile(profile, columns)
