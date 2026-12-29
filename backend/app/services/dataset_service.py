import uuid
from datetime import datetime, timezone
from pathlib import Path

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from sqlalchemy import func

from app.engine.loader import (
    DatasetLoadError,
    build_preview,
    extract_schema_summary,
    load_dataframe,
    normalize_extension,
)
from app.engine.schema_diff import diff_schemas, extract_schema_snapshot
from app.extensions import db
from app.models.anomaly import AnomalyResult
from app.models.dataset import Dataset, DatasetVersion
from app.models.monitoring import SchemaSnapshot
from app.models.quality import QualityAssessment
from app.models.validation import QualityIssue
from app.services.notification_service import create_notification
from app.services.storage_service import StorageError, get_storage_backend
from app.utils.errors import ApiError


def _get_owned_dataset(user_id: str, dataset_id: str) -> Dataset:
    dataset = Dataset.query.filter(
        Dataset.id == dataset_id,
        Dataset.user_id == user_id,
        Dataset.deleted_at.is_(None),
    ).first()
    if dataset is None:
        raise ApiError("Dataset not found.", 404, "dataset_not_found")
    return dataset


def _get_dataset_version(dataset: Dataset, version_id: str | None = None) -> DatasetVersion:
    if version_id:
        for version in dataset.versions:
            if version.id == version_id:
                return version
        raise ApiError("Dataset version not found.", 404, "version_not_found")
    current = dataset.get_current_version()
    if current is None:
        raise ApiError("Dataset has no uploaded versions.", 404, "version_not_found")
    return current


def upload_dataset(
    user_id: str,
    file_obj: FileStorage,
    name: str | None = None,
    description: str | None = None,
) -> Dataset:
    raw_filename = (file_obj.filename or "").strip()
    if not raw_filename:
        raise ApiError("No file selected for upload.", 400, "missing_file")

    try:
        file_format = normalize_extension(raw_filename)
    except DatasetLoadError as exc:
        raise ApiError(str(exc), 400, "unsupported_format") from exc

    safe_original_name = secure_filename(raw_filename) or f"dataset.{file_format}"
    dataset_name = (name or "").strip()
    if not dataset_name:
        dataset_name = Path(safe_original_name).stem.replace("_", " ").replace("-", " ").strip() or "Untitled Dataset"
    if len(dataset_name) > 200:
        raise ApiError("Dataset name must be 200 characters or fewer.", 400, "validation_error")

    clean_description = description.strip() if isinstance(description, str) and description.strip() else None
    dataset_id = str(uuid.uuid4())
    storage = get_storage_backend()

    try:
        storage_key, file_size, checksum = storage.save(
            stream=file_obj.stream,
            user_id=user_id,
            dataset_id=dataset_id,
            version_number=1,
            extension=file_format,
        )
    except StorageError as exc:
        raise ApiError(str(exc), 500, "storage_error") from exc

    if file_size == 0:
        storage.delete(storage_key)
        raise ApiError("Uploaded file is empty.", 400, "empty_file")

    try:
        stored_path = storage.resolve_path(storage_key)
        df = load_dataframe(stored_path, file_format)
        schema_summary = extract_schema_summary(df)
        row_count = int(df.shape[0])
        col_count = int(df.shape[1])
    except DatasetLoadError as exc:
        storage.delete(storage_key)
        raise ApiError(str(exc), 400, "invalid_dataset_file") from exc
    except Exception as exc:
        storage.delete(storage_key)
        raise ApiError(f"Failed to process uploaded file: {exc}", 400, "invalid_dataset_file") from exc

    version_id = str(uuid.uuid4())
    dataset = Dataset(
        id=dataset_id,
        user_id=user_id,
        name=dataset_name,
        description=clean_description,
        current_version_id=version_id,
        status="active",
    )
    version = DatasetVersion(
        id=version_id,
        dataset_id=dataset_id,
        version_number=1,
        original_filename=safe_original_name,
        storage_key=storage_key,
        file_format=file_format,
        file_size_bytes=file_size,
        row_count=row_count,
        col_count=col_count,
        columns_json=schema_summary,
        checksum_sha256=checksum,
        status="ready",
    )

    db.session.add(dataset)
    db.session.add(version)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        storage.delete(storage_key)
        raise

    db.session.refresh(dataset)
    return dataset


def list_datasets(
    user_id: str,
    page: int = 1,
    per_page: int = 20,
    search: str | None = None,
    file_format: str | None = None,
) -> tuple[list[Dataset], int]:
    query = Dataset.query.filter(
        Dataset.user_id == user_id,
        Dataset.deleted_at.is_(None),
    )

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(Dataset.name.ilike(term))

    if file_format and file_format.strip():
        fmt = file_format.strip().lower()
        query = query.join(DatasetVersion, Dataset.current_version_id == DatasetVersion.id).filter(
            DatasetVersion.file_format == fmt
        )

    total = query.count()
    items = (
        query.order_by(Dataset.updated_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    return items, total


def get_dataset_detail(user_id: str, dataset_id: str) -> Dataset:
    return _get_owned_dataset(user_id, dataset_id)


def update_dataset(
    user_id: str,
    dataset_id: str,
    name: str | None = None,
    description: str | None = None,
    description_provided: bool = False,
) -> Dataset:
    dataset = _get_owned_dataset(user_id, dataset_id)
    if name is not None:
        dataset.name = name.strip()
    if description_provided:
        dataset.description = description.strip() if isinstance(description, str) and description.strip() else None
    db.session.commit()
    db.session.refresh(dataset)
    return dataset


def delete_dataset(user_id: str, dataset_id: str) -> None:
    dataset = _get_owned_dataset(user_id, dataset_id)
    dataset.deleted_at = datetime.now(timezone.utc)
    dataset.status = "deleted"
    db.session.commit()


def preview_dataset(
    user_id: str,
    dataset_id: str,
    page: int = 1,
    per_page: int = 25,
    version_id: str | None = None,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)
    storage = get_storage_backend()
    try:
        file_path = storage.resolve_path(version.storage_key)
        df = load_dataframe(file_path, version.file_format)
    except (StorageError, DatasetLoadError) as exc:
        raise ApiError(str(exc), 500, "preview_unavailable") from exc

    preview = build_preview(df, page=page, per_page=per_page)
    preview["dataset_id"] = dataset.id
    preview["version_id"] = version.id
    preview["version_number"] = version.version_number
    return preview


def get_download_info(
    user_id: str,
    dataset_id: str,
    version_id: str | None = None,
) -> tuple[Path, str]:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)
    storage = get_storage_backend()
    try:
        file_path = storage.resolve_path(version.storage_key)
    except StorageError as exc:
        raise ApiError(str(exc), 404, "file_not_found") from exc
    return file_path, version.original_filename


def _snapshot_for_version(dataset_id: str, version: DatasetVersion) -> list[dict]:
    snap = SchemaSnapshot.query.filter_by(version_id=version.id).first()
    if snap is not None:
        return snap.schema_json or []
    storage = get_storage_backend()
    df = load_dataframe(storage.resolve_path(version.storage_key), version.file_format)
    schema = extract_schema_snapshot(df)
    db.session.add(
        SchemaSnapshot(dataset_id=dataset_id, version_id=version.id, schema_json=schema)
    )
    return schema


def upload_dataset_version(
    user_id: str,
    dataset_id: str,
    file_obj: FileStorage,
) -> tuple[Dataset, DatasetVersion, dict | None]:
    """Upload a new versioned snapshot onto an existing dataset and record schema changes."""
    dataset = _get_owned_dataset(user_id, dataset_id)
    raw_filename = (file_obj.filename or "").strip()
    if not raw_filename:
        raise ApiError("No file selected for upload.", 400, "missing_file")

    try:
        file_format = normalize_extension(raw_filename)
    except DatasetLoadError as exc:
        raise ApiError(str(exc), 400, "unsupported_format") from exc

    prev_version = dataset.get_current_version()
    max_num = max((v.version_number for v in dataset.versions), default=0)
    next_num = max_num + 1
    safe_original_name = secure_filename(raw_filename) or f"dataset_v{next_num}.{file_format}"

    storage = get_storage_backend()
    try:
        storage_key, file_size, checksum = storage.save(
            stream=file_obj.stream,
            user_id=user_id,
            dataset_id=dataset.id,
            version_number=next_num,
            extension=file_format,
        )
    except StorageError as exc:
        raise ApiError(str(exc), 500, "storage_error") from exc

    if file_size == 0:
        storage.delete(storage_key)
        raise ApiError("Uploaded file is empty.", 400, "empty_file")

    try:
        stored_path = storage.resolve_path(storage_key)
        df = load_dataframe(stored_path, file_format)
        schema_summary = extract_schema_summary(df)
        new_snapshot = extract_schema_snapshot(df)
        row_count = int(df.shape[0])
        col_count = int(df.shape[1])
    except DatasetLoadError as exc:
        storage.delete(storage_key)
        raise ApiError(str(exc), 400, "invalid_dataset_file") from exc
    except Exception as exc:
        storage.delete(storage_key)
        raise ApiError(f"Failed to process uploaded file: {exc}", 400, "invalid_dataset_file") from exc

    version_id = str(uuid.uuid4())
    new_version = DatasetVersion(
        id=version_id,
        dataset_id=dataset.id,
        version_number=next_num,
        original_filename=safe_original_name,
        storage_key=storage_key,
        file_format=file_format,
        file_size_bytes=file_size,
        row_count=row_count,
        col_count=col_count,
        columns_json=schema_summary,
        checksum_sha256=checksum,
        status="ready",
    )
    db.session.add(new_version)
    db.session.flush()
    db.session.add(
        SchemaSnapshot(dataset_id=dataset.id, version_id=new_version.id, schema_json=new_snapshot)
    )

    schema_diff = None
    if prev_version is not None:
        try:
            prev_snapshot = _snapshot_for_version(dataset.id, prev_version)
            schema_diff = diff_schemas(prev_snapshot, new_snapshot)
            if schema_diff["has_changes"]:
                db.session.add(
                    QualityIssue(
                        dataset_id=dataset.id,
                        version_id=new_version.id,
                        category="schema_change",
                        title=f"Schema changed in v{next_num} (vs v{prev_version.version_number})",
                        description=schema_diff["summary"],
                        severity="High" if schema_diff["has_breaking_changes"] else "Medium",
                        status="Open",
                        affected_count=(
                            len(schema_diff["added_columns"])
                            + len(schema_diff["removed_columns"])
                            + len(schema_diff["type_changes"])
                            + len(schema_diff["nullability_shifts"])
                        ),
                        sample_values_json=[],
                        evidence_json=schema_diff,
                    )
                )
                if schema_diff["has_breaking_changes"]:
                    create_notification(
                        user_id=user_id,
                        dataset_id=dataset.id,
                        notif_type="schema_change",
                        severity="High",
                        title=f"Breaking schema change in {dataset.name} (v{next_num})",
                        message=schema_diff["summary"],
                        link=f"/datasets/{dataset.id}",
                    )
        except Exception:
            schema_diff = None

    dataset.current_version_id = new_version.id
    dataset.updated_at = datetime.now(timezone.utc)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        storage.delete(storage_key)
        raise

    db.session.refresh(dataset)
    return dataset, new_version, schema_diff


def _issue_signature(issue: QualityIssue) -> tuple:
    return (issue.rule_id or "", issue.column_name or "", issue.category, issue.title)


def compare_dataset_versions(
    user_id: str,
    dataset_id: str,
    base_version_id: str,
    target_version_id: str,
) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    base_ver = _get_dataset_version(dataset, base_version_id)
    target_ver = _get_dataset_version(dataset, target_version_id)

    try:
        base_schema = _snapshot_for_version(dataset.id, base_ver)
        target_schema = _snapshot_for_version(dataset.id, target_ver)
        db.session.commit()
    except (StorageError, DatasetLoadError) as exc:
        raise ApiError(str(exc), 500, "version_comparison_failed") from exc

    schema_diff = diff_schemas(base_schema, target_schema)

    base_qa = (
        QualityAssessment.query.filter_by(dataset_id=dataset.id, version_id=base_ver.id)
        .order_by(QualityAssessment.created_at.desc())
        .first()
    )
    target_qa = (
        QualityAssessment.query.filter_by(dataset_id=dataset.id, version_id=target_ver.id)
        .order_by(QualityAssessment.created_at.desc())
        .first()
    )

    dim_deltas = {}
    for dim in ("completeness", "uniqueness", "validity", "consistency", "timeliness"):
        b_score = (base_qa.dimension_scores_json or {}).get(dim, {}).get("score") if base_qa else None
        t_score = (target_qa.dimension_scores_json or {}).get(dim, {}).get("score") if target_qa else None
        dim_deltas[dim] = {
            "base": b_score,
            "target": t_score,
            "delta": round(t_score - b_score, 2) if b_score is not None and t_score is not None else None,
        }

    base_issues = QualityIssue.query.filter_by(dataset_id=dataset.id, version_id=base_ver.id).all()
    target_issues = QualityIssue.query.filter_by(dataset_id=dataset.id, version_id=target_ver.id).all()
    base_sigs = {_issue_signature(i): i for i in base_issues}
    target_sigs = {_issue_signature(i): i for i in target_issues}

    new_issues = [i.to_dict() for sig, i in target_sigs.items() if sig not in base_sigs]
    resolved_issues = [i.to_dict() for sig, i in base_sigs.items() if sig not in target_sigs]
    persisting_count = sum(1 for sig in target_sigs if sig in base_sigs)

    def _anom_counts(ver_id: str) -> dict[str, int]:
        return {
            m: int(c)
            for m, c in db.session.query(AnomalyResult.method, func.count(AnomalyResult.id))
            .filter_by(dataset_id=dataset.id, version_id=ver_id)
            .group_by(AnomalyResult.method)
            .all()
        }

    base_anom = _anom_counts(base_ver.id)
    target_anom = _anom_counts(target_ver.id)

    return {
        "dataset_id": dataset.id,
        "base_version": base_ver.to_dict(),
        "target_version": target_ver.to_dict(),
        "deltas": {
            "row_count": target_ver.row_count - base_ver.row_count,
            "col_count": target_ver.col_count - base_ver.col_count,
            "file_size_bytes": target_ver.file_size_bytes - base_ver.file_size_bytes,
            "overall_score": (
                round(target_qa.overall_score - base_qa.overall_score, 2)
                if base_qa and target_qa
                else None
            ),
        },
        "quality": {
            "base": base_qa.to_dict() if base_qa else None,
            "target": target_qa.to_dict() if target_qa else None,
            "dimensions": dim_deltas,
        },
        "schema_diff": schema_diff,
        "issues": {
            "base_count": len(base_issues),
            "target_count": len(target_issues),
            "new_issues": new_issues,
            "resolved_issues": resolved_issues,
            "persisting_count": persisting_count,
        },
        "anomalies": {
            "base": base_anom,
            "target": target_anom,
            "base_total": sum(base_anom.values()),
            "target_total": sum(target_anom.values()),
        },
    }
