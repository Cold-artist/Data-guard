from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from app.services.profiling_service import get_profile, run_profile
from app.utils.auth import get_current_user
from app.utils.responses import success_response

profiling_bp = Blueprint("profiling", __name__, url_prefix="/api/datasets")


@profiling_bp.post("/<dataset_id>/profile")
@jwt_required()
def trigger_profile(dataset_id: str):
    user = get_current_user()
    version_id = request.args.get("version_id")
    if not version_id and request.is_json:
        payload = request.get_json(silent=True) or {}
        if isinstance(payload, dict):
            version_id = payload.get("version_id")
    data = run_profile(user_id=user.id, dataset_id=dataset_id, version_id=version_id)
    return success_response(data)


@profiling_bp.get("/<dataset_id>/profile")
@jwt_required()
def fetch_profile(dataset_id: str):
    user = get_current_user()
    version_id = request.args.get("version_id")
    data = get_profile(user_id=user.id, dataset_id=dataset_id, version_id=version_id)
    return success_response(data)
