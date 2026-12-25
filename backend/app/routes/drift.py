from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from app.schemas.drift import CompareDriftSchema
from app.services.drift_service import (
    compare_drift,
    get_or_create_schema_snapshot,
    list_drift_history,
)
from app.utils.auth import get_current_user
from app.utils.errors import ApiError
from app.utils.responses import success_response

drift_bp = Blueprint("drift", __name__, url_prefix="/api")
compare_schema = CompareDriftSchema()


@drift_bp.post("/drift/compare")
@jwt_required()
def post_compare_drift():
    user = get_current_user()
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be valid JSON.", 400, "invalid_json")
    data = compare_schema.load(payload)
    result = compare_drift(
        user_id=user.id,
        reference_dataset_id=data["reference_dataset_id"],
        current_dataset_id=data["current_dataset_id"],
        reference_version_id=data.get("reference_version_id"),
        current_version_id=data.get("current_version_id"),
        nullability_shift_threshold=data["nullability_shift_threshold"],
    )
    return success_response({"assessment": result}, status_code=201)


@drift_bp.get("/drift/history")
@jwt_required()
def get_drift_history():
    user = get_current_user()
    dataset_id = request.args.get("dataset_id") or None
    return success_response({"items": list_drift_history(user.id, dataset_id=dataset_id)})


@drift_bp.get("/datasets/<dataset_id>/schema")
@jwt_required()
def get_dataset_schema(dataset_id: str):
    user = get_current_user()
    version_id = request.args.get("version_id") or None
    snap = get_or_create_schema_snapshot(user.id, dataset_id, version_id=version_id)
    return success_response({"schema": snap})
