from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from app.schemas.issue import UpdateIssueSchema
from app.services.issue_service import get_issue_detail, list_issues, update_issue
from app.utils.auth import get_current_user
from app.utils.errors import ApiError
from app.utils.responses import paginated_response, success_response

issues_bp = Blueprint("issues", __name__, url_prefix="/api/issues")
update_issue_schema = UpdateIssueSchema()


def _parse_int(name: str, default: int, min_v: int, max_v: int) -> int:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return default
    try:
        val = int(raw)
    except ValueError as exc:
        raise ApiError(f"Query parameter '{name}' must be an integer.", 400, "validation_error") from exc
    return max(min_v, min(val, max_v))


@issues_bp.get("")
@jwt_required()
def get_issues():
    user = get_current_user()
    page = _parse_int("page", 1, 1, 10000)
    per_page = _parse_int("per_page", 20, 1, 100)
    items, total = list_issues(
        user_id=user.id,
        dataset_id=request.args.get("dataset_id") or None,
        severity=request.args.get("severity") or None,
        status=request.args.get("status") or None,
        category=request.args.get("category") or None,
        search=request.args.get("search") or None,
        page=page,
        per_page=per_page,
    )
    return paginated_response(items, page=page, per_page=per_page, total=total)


@issues_bp.get("/<issue_id>")
@jwt_required()
def get_issue(issue_id: str):
    user = get_current_user()
    return success_response({"issue": get_issue_detail(user.id, issue_id)})


@issues_bp.patch("/<issue_id>")
@jwt_required()
def patch_issue(issue_id: str):
    user = get_current_user()
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be valid JSON.", 400, "invalid_json")
    data = update_issue_schema.load(payload)
    updated = update_issue(
        user_id=user.id,
        issue_id=issue_id,
        status=data.get("status"),
        notes=data.get("notes"),
        notes_provided="notes" in data,
    )
    return success_response({"issue": updated})
