from flask import Blueprint, request, send_file
from flask_jwt_extended import jwt_required

from app.schemas.dataset import UpdateDatasetSchema
from app.services.dataset_service import (
    compare_dataset_versions,
    delete_dataset,
    get_dataset_detail,
    get_download_info,
    list_datasets,
    preview_dataset,
    update_dataset,
    upload_dataset,
    upload_dataset_version,
)
from app.utils.auth import get_current_user
from app.utils.errors import ApiError
from app.utils.responses import paginated_response, success_response

datasets_bp = Blueprint("datasets", __name__, url_prefix="/api/datasets")
update_dataset_schema = UpdateDatasetSchema()


def _parse_int_arg(name: str, default: int, min_val: int, max_val: int) -> int:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return default
    try:
        val = int(raw)
    except ValueError as exc:
        raise ApiError(f"Query parameter '{name}' must be an integer.", 400, "validation_error") from exc
    return max(min_val, min(val, max_val))


@datasets_bp.post("")
@jwt_required()
def create_dataset():
    user = get_current_user()
    file_obj = request.files.get("file")
    if file_obj is None:
        raise ApiError("A dataset file is required under field 'file'.", 400, "missing_file")

    dataset = upload_dataset(
        user_id=user.id,
        file_obj=file_obj,
        name=request.form.get("name"),
        description=request.form.get("description"),
    )
    return success_response({"dataset": dataset.to_dict(include_versions=True)}, status_code=201)


@datasets_bp.get("")
@jwt_required()
def get_datasets():
    user = get_current_user()
    page = _parse_int_arg("page", 1, 1, 10000)
    per_page = _parse_int_arg("per_page", 20, 1, 100)
    search = request.args.get("search")
    file_format = request.args.get("format")

    items, total = list_datasets(
        user_id=user.id,
        page=page,
        per_page=per_page,
        search=search,
        file_format=file_format,
    )
    return paginated_response(
        [item.to_dict() for item in items],
        page=page,
        per_page=per_page,
        total=total,
    )


@datasets_bp.get("/<dataset_id>")
@jwt_required()
def get_dataset(dataset_id: str):
    user = get_current_user()
    dataset = get_dataset_detail(user.id, dataset_id)
    return success_response({"dataset": dataset.to_dict(include_versions=True)})


@datasets_bp.patch("/<dataset_id>")
@jwt_required()
def patch_dataset(dataset_id: str):
    user = get_current_user()
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be valid JSON.", 400, "invalid_json")
    data = update_dataset_schema.load(payload)
    dataset = update_dataset(
        user_id=user.id,
        dataset_id=dataset_id,
        name=data.get("name"),
        description=data.get("description"),
        description_provided="description" in data,
    )
    return success_response({"dataset": dataset.to_dict(include_versions=True)})


@datasets_bp.delete("/<dataset_id>")
@jwt_required()
def remove_dataset(dataset_id: str):
    user = get_current_user()
    delete_dataset(user.id, dataset_id)
    return success_response({"message": "Dataset deleted successfully."})


@datasets_bp.get("/<dataset_id>/preview")
@jwt_required()
def get_dataset_preview(dataset_id: str):
    user = get_current_user()
    page = _parse_int_arg("page", 1, 1, 100000)
    per_page = _parse_int_arg("per_page", 25, 1, 200)
    version_id = request.args.get("version_id")
    preview = preview_dataset(
        user_id=user.id,
        dataset_id=dataset_id,
        page=page,
        per_page=per_page,
        version_id=version_id,
    )
    return success_response(preview)


@datasets_bp.get("/<dataset_id>/versions")
@jwt_required()
def get_dataset_versions(dataset_id: str):
    user = get_current_user()
    dataset = get_dataset_detail(user.id, dataset_id)
    return success_response({"versions": [v.to_dict() for v in dataset.versions]})


@datasets_bp.post("/<dataset_id>/versions")
@jwt_required()
def create_dataset_version(dataset_id: str):
    user = get_current_user()
    file_obj = request.files.get("file")
    if file_obj is None:
        raise ApiError("A dataset file is required under field 'file'.", 400, "missing_file")
    dataset, new_version, schema_diff = upload_dataset_version(
        user_id=user.id,
        dataset_id=dataset_id,
        file_obj=file_obj,
    )
    return success_response(
        {
            "dataset": dataset.to_dict(include_versions=True),
            "version": new_version.to_dict(),
            "schema_diff": schema_diff,
        },
        status_code=201,
    )


@datasets_bp.get("/<dataset_id>/compare")
@jwt_required()
def compare_versions(dataset_id: str):
    user = get_current_user()
    base_version_id = request.args.get("base_version_id")
    target_version_id = request.args.get("target_version_id")
    if not base_version_id or not target_version_id:
        raise ApiError(
            "Both 'base_version_id' and 'target_version_id' query parameters are required.",
            400,
            "validation_error",
        )
    comparison = compare_dataset_versions(
        user_id=user.id,
        dataset_id=dataset_id,
        base_version_id=base_version_id,
        target_version_id=target_version_id,
    )
    return success_response({"comparison": comparison})


@datasets_bp.get("/<dataset_id>/download")
@jwt_required()
def download_dataset(dataset_id: str):
    user = get_current_user()
    version_id = request.args.get("version_id")
    file_path, download_name = get_download_info(
        user_id=user.id,
        dataset_id=dataset_id,
        version_id=version_id,
    )
    return send_file(
        file_path,
        as_attachment=True,
        download_name=download_name,
    )
