import hashlib

from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models.user import User
from app.utils.errors import ApiError


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def get_current_user() -> User:
    user_id = get_jwt_identity()
    if not user_id:
        raise ApiError("Authentication required.", 401, "unauthorized")

    user = db.session.get(User, user_id)
    if user is None or not user.is_active:
        raise ApiError("User account is unavailable.", 401, "unauthorized")
    return user
