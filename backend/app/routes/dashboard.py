from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from app.services.dashboard_service import get_dashboard_summary
from app.utils.auth import get_current_user
from app.utils.errors import ApiError
from app.utils.responses import success_response

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("/summary")
@jwt_required()
def dashboard_summary():
    user = get_current_user()
    dataset_id = request.args.get("dataset_id") or None
    raw_days = request.args.get("days")
    days = None
    if raw_days:
        try:
            days = int(raw_days)
        except ValueError as exc:
            raise ApiError("Query parameter 'days' must be an integer.", 400, "validation_error") from exc
        if days < 1 or days > 3650:
            raise ApiError("Query parameter 'days' must be between 1 and 3650.", 400, "validation_error")

    summary = get_dashboard_summary(user_id=user.id, dataset_id=dataset_id, days=days)
    return success_response(summary)
