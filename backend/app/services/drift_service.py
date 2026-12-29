from app.engine.drift import compare_dataframes
from app.engine.loader import DatasetLoadError, load_dataframe
from app.engine.schema_diff import extract_schema_snapshot
from app.extensions import db
from app.models.dataset import Dataset
from app.models.monitoring import DriftAssessment, SchemaSnapshot
from app.services.dataset_service import _get_dataset_version, _get_owned_dataset
from app.services.notification_service import create_notification
from app.services.storage_service import StorageError, get_storage_backend
from app.utils.errors import ApiError


def _upsert_schema_snapshot(dataset_id: str, version_id: str, schema: list[dict]) -> SchemaSnapshot:
    snap = SchemaSnapshot.query.filter_by(version_id=version_id).first()
    if snap is None:
        snap = SchemaSnapshot(dataset_id=dataset_id, version_id=version_id, schema_json=schema)
        db.session.add(snap)
    else:
        snap.schema_json = schema
    return snap


def get_or_create_schema_snapshot(
    user_id: str,
    dataset_id: str,
    version_id: str | None = None,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)

    snap = SchemaSnapshot.query.filter_by(version_id=version.id).first()
    if snap is None:
        storage = get_storage_backend()
        try:
            df = load_dataframe(storage.resolve_path(version.storage_key), version.file_format)
        except (StorageError, DatasetLoadError) as exc:
            raise ApiError(str(exc), 500, "schema_snapshot_failed") from exc
        schema = extract_schema_snapshot(df)
        snap = _upsert_schema_snapshot(dataset.id, version.id, schema)
        db.session.commit()

    return snap.to_dict()


def compare_drift(
    user_id: str,
    reference_dataset_id: str,
    current_dataset_id: str,
    reference_version_id: str | None = None,
    current_version_id: str | None = None,
    nullability_shift_threshold: float = 10.0,
) -> dict:
    ref_ds = _get_owned_dataset(user_id, reference_dataset_id)
    curr_ds = _get_owned_dataset(user_id, current_dataset_id)
    ref_ver = _get_dataset_version(ref_ds, reference_version_id)
    curr_ver = _get_dataset_version(curr_ds, current_version_id)

    storage = get_storage_backend()
    try:
        ref_df = load_dataframe(storage.resolve_path(ref_ver.storage_key), ref_ver.file_format)
        curr_df = load_dataframe(storage.resolve_path(curr_ver.storage_key), curr_ver.file_format)
    except (StorageError, DatasetLoadError) as exc:
        raise ApiError(str(exc), 500, "drift_comparison_failed") from exc

    comparison = compare_dataframes(
        ref_df=ref_df,
        curr_df=curr_df,
        nullability_shift_threshold=nullability_shift_threshold,
    )

    _upsert_schema_snapshot(ref_ds.id, ref_ver.id, comparison["reference_schema"])
    _upsert_schema_snapshot(curr_ds.id, curr_ver.id, comparison["current_schema"])

    assessment = DriftAssessment(
        dataset_id=curr_ds.id,
        reference_dataset_id=ref_ds.id,
        reference_version_id=ref_ver.id,
        current_version_id=curr_ver.id,
        overall_status=comparison["overall_status"],
        evaluated_columns_count=comparison["evaluated_columns_count"],
        drifted_columns_count=comparison["drifted_columns_count"],
        schema_diff_json=comparison["schema_diff"],
        results_json=comparison["columns"],
    )
    db.session.add(assessment)
    if comparison["overall_status"] == "Significant Drift":
        create_notification(
            user_id=user_id,
            dataset_id=curr_ds.id,
            notif_type="drift_detected",
            severity="High",
            title=f"Significant drift detected in {curr_ds.name}",
            message=f"{comparison['drifted_columns_count']} column(s) drifted vs {ref_ds.name}.",
            link="/drift",
        )
    db.session.commit()

    payload = assessment.to_dict()
    payload["reference_dataset_name"] = ref_ds.name
    payload["current_dataset_name"] = curr_ds.name
    return payload


def list_drift_history(user_id: str, dataset_id: str | None = None) -> list[dict]:
    owned_ds = Dataset.query.filter(
        Dataset.user_id == user_id,
        Dataset.deleted_at.is_(None),
    ).all()
    ds_ids = [d.id for d in owned_ds]
    name_map = {d.id: d.name for d in owned_ds}
    if not ds_ids:
        return []

    query = DriftAssessment.query.filter(DriftAssessment.dataset_id.in_(ds_ids))
    if dataset_id:
        query = query.filter(DriftAssessment.dataset_id == dataset_id)

    records = query.order_by(DriftAssessment.created_at.desc()).limit(25).all()
    items = []
    for r in records:
        d = r.to_dict()
        d["current_dataset_name"] = name_map.get(r.dataset_id, "Dataset")
        d["reference_dataset_name"] = name_map.get(r.reference_dataset_id or r.dataset_id, "Dataset")
        items.append(d)
    return items
