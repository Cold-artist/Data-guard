from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from app.schemas.quality import RunQualitySchema, UpdateColumnWeightsSchema
from app.services.quality_service import (
    get_quality_summary,
    run_quality_assessment,
    update_column_weights,
)
from app.utils.auth import get_current_user
from app.utils.errors import ApiError
from app.utils.responses import success_response

quality_bp = Blueprint("quality", __name__, url_prefix="/api/datasets")
run_quality_schema = RunQualitySchema()
update_col_weights_schema = UpdateColumnWeightsSchema()


@quality_bp.post("/<dataset_id>/quality")
@jwt_required()
def trigger_quality_assessment(dataset_id: str):
    user = get_current_user()
    raw_body = request.get_json(silent=True) if request.is_json else {}
    if raw_body is None:
        raw_body = {}
    if not isinstance(raw_body, dict):
        raise ApiError("Request body must be valid JSON.", 400, "invalid_json")

    data = run_quality_schema.load(raw_body)
    version_id = request.args.get("version_id") or data.get("version_id")
    result = run_quality_assessment(
        user_id=user.id,
        dataset_id=dataset_id,
        version_id=version_id,
        weights=data.get("weights"),
        max_age_days=data.get("max_age_days", 90),
        timeliness_column=data.get("timeliness_column"),
        column_weights=data.get("column_weights"),
    )
    return success_response(result)


@quality_bp.get("/<dataset_id>/quality")
@jwt_required()
def fetch_quality_summary(dataset_id: str):
    user = get_current_user()
    version_id = request.args.get("version_id")
    result = get_quality_summary(
        user_id=user.id,
        dataset_id=dataset_id,
        version_id=version_id,
    )
    return success_response(result)


@quality_bp.patch("/<dataset_id>/quality/column-weights")
@jwt_required()
def patch_column_weights(dataset_id: str):
    user = get_current_user()
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be valid JSON.", 400, "invalid_json")

    data = update_col_weights_schema.load(payload)
    result = update_column_weights(
        user_id=user.id,
        dataset_id=dataset_id,
        column_weights=data["column_weights"],
        version_id=data.get("version_id"),
    )
    return success_response(result)
