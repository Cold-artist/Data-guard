from app.extensions import db
from app.models.notification import Notification
from app.utils.errors import ApiError


def create_notification(
    user_id: str,
    notif_type: str,
    severity: str,
    title: str,
    message: str,
    dataset_id: str | None = None,
    link: str | None = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        dataset_id=dataset_id,
        type=notif_type,
        severity=severity,
        title=title[:200],
        message=message,
        link=link,
    )
    db.session.add(notif)
    return notif


def list_notifications(user_id: str, limit: int = 30) -> dict:
    items = (
        Notification.query.filter_by(user_id=user_id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
        .all()
    )
    unread_count = Notification.query.filter_by(user_id=user_id, is_read=False).count()
    return {
        "items": [n.to_dict() for n in items],
        "unread_count": int(unread_count),
    }


def mark_read(user_id: str, notification_id: str) -> dict:
    notif = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
    if notif is None:
        raise ApiError("Notification not found.", 404, "notification_not_found")
    notif.is_read = True
    db.session.commit()
    return notif.to_dict()


def mark_all_read(user_id: str) -> int:
    count = Notification.query.filter_by(user_id=user_id, is_read=False).update(
        {"is_read": True}
    )
    db.session.commit()
    return int(count)
