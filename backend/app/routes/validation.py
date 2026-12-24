from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from app.schemas.validation import CreateRuleSchema, UpdateRuleSchema
from app.services.validation_service import (
    create_rule,
    delete_rule,
    get_validation_results,
    list_rules,
    run_validation,
    update_rule,
)
from app.utils.auth import get_current_user
from app.utils.errors import ApiError
from app.utils.responses import success_response

validation_bp = Blueprint("validation", __name__, url_prefix="/api/datasets")
create_rule_schema = CreateRuleSchema()
update_rule_schema = UpdateRuleSchema()


def _json_body() -> dict:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be valid JSON.", 400, "invalid_json")
    return payload


@validation_bp.get("/<dataset_id>/rules")
@jwt_required()
def get_rules(dataset_id: str):
    user = get_current_user()
    return success_response({"rules": list_rules(user.id, dataset_id)})


@validation_bp.post("/<dataset_id>/rules")
@jwt_required()
def add_rule(dataset_id: str):
    user = get_current_user()
    data = create_rule_schema.load(_json_body())
    rule = create_rule(user.id, dataset_id, data)
    return success_response({"rule": rule}, status_code=201)


@validation_bp.patch("/<dataset_id>/rules/<rule_id>")
@jwt_required()
def patch_rule(dataset_id: str, rule_id: str):
    user = get_current_user()
    data = update_rule_schema.load(_json_body())
    rule = update_rule(user.id, dataset_id, rule_id, data)
    return success_response({"rule": rule})


@validation_bp.delete("/<dataset_id>/rules/<rule_id>")
@jwt_required()
def remove_rule(dataset_id: str, rule_id: str):
    user = get_current_user()
    delete_rule(user.id, dataset_id, rule_id)
    return success_response({"message": "Validation rule deleted."})


@validation_bp.post("/<dataset_id>/validate")
@jwt_required()
def trigger_validation(dataset_id: str):
    user = get_current_user()
    version_id = request.args.get("version_id")
    summary = run_validation(user.id, dataset_id, version_id=version_id)
    return success_response(summary)


@validation_bp.get("/<dataset_id>/validation-results")
@jwt_required()
def fetch_validation_results(dataset_id: str):
    user = get_current_user()
    version_id = request.args.get("version_id")
    return success_response(get_validation_results(user.id, dataset_id, version_id=version_id))
