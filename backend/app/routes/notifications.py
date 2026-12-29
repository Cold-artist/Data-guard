from flask import Blueprint
from flask_jwt_extended import jwt_required

from app.services.notification_service import (
    list_notifications,
    mark_all_read,
    mark_read,
)
from app.utils.auth import get_current_user
from app.utils.responses import success_response

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notifications_bp.get("")
@jwt_required()
def get_notifications():
    user = get_current_user()
    return success_response(list_notifications(user.id))


@notifications_bp.post("/<notification_id>/read")
@jwt_required()
def read_notification(notification_id: str):
    user = get_current_user()
    return success_response({"notification": mark_read(user.id, notification_id)})


@notifications_bp.post("/read-all")
@jwt_required()
def read_all_notifications():
    user = get_current_user()
    updated = mark_all_read(user.id)
    return success_response({"updated_count": updated})
