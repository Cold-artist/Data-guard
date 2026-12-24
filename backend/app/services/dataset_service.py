import uuid
from datetime import datetime, timezone
from pathlib import Path

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app.engine.loader import (
    DatasetLoadError,
    build_preview,
    extract_schema_summary,
    load_dataframe,
    normalize_extension,
)
from app.extensions import db
from app.models.dataset import Dataset, DatasetVersion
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
