import secrets
from datetime import datetime, timedelta, timezone

from flask import current_app
from flask_jwt_extended import create_access_token, create_refresh_token
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models.user import PasswordResetToken, TokenBlocklist, User
from app.utils.auth import hash_token
from app.utils.errors import ApiError


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _issue_tokens(user: User) -> dict:
    additional_claims = {"role": user.role}
    access_token = create_access_token(
        identity=user.id, additional_claims=additional_claims
    )
    refresh_token = create_refresh_token(identity=user.id)
    expires_in = int(current_app.config["JWT_ACCESS_TOKEN_EXPIRES"].total_seconds())
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer",
        "expires_in": expires_in,
    }


def register_user(email: str, password: str, full_name: str) -> tuple[User, dict]:
    normalized_email = _normalize_email(email)
    existing = User.query.filter_by(email=normalized_email).first()
    if existing is not None:
        raise ApiError("An account with this email already exists.", 409, "email_exists")

    user = User(
        email=normalized_email,
        password_hash=generate_password_hash(password),
        full_name=full_name.strip(),
        role="user",
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError("An account with this email already exists.", 409, "email_exists") from exc

    return user, _issue_tokens(user)


def authenticate_user(email: str, password: str) -> tuple[User, dict]:
    normalized_email = _normalize_email(email)
    user = User.query.filter_by(email=normalized_email).first()
    if user is None or not check_password_hash(user.password_hash, password):
        raise ApiError("Invalid email or password.", 401, "invalid_credentials")
    if not user.is_active:
        raise ApiError("This account has been deactivated.", 403, "account_inactive")

    return user, _issue_tokens(user)


def refresh_access_token(user: User) -> dict:
    access_token = create_access_token(
        identity=user.id, additional_claims={"role": user.role}
    )
    expires_in = int(current_app.config["JWT_ACCESS_TOKEN_EXPIRES"].total_seconds())
    return {
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": expires_in,
    }


def revoke_token(jti: str, token_type: str, user_id: str | None, exp_timestamp: int) -> None:
    if not jti:
        return
    if TokenBlocklist.query.filter_by(jti=jti).first() is not None:
        return
    expires_at = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
    entry = TokenBlocklist(
        jti=jti,
        token_type=token_type,
        user_id=user_id,
        expires_at=expires_at,
    )
    db.session.add(entry)
    db.session.commit()


def update_profile(user: User, full_name: str) -> User:
    user.full_name = full_name.strip()
    db.session.commit()
    return user


def change_password(user: User, current_password: str, new_password: str) -> None:
    if not check_password_hash(user.password_hash, current_password):
        raise ApiError("Current password is incorrect.", 400, "invalid_password")
    if current_password == new_password:
        raise ApiError(
            "New password must be different from the current password.",
            400,
            "password_unchanged",
        )
    user.password_hash = generate_password_hash(new_password)
    db.session.commit()


def create_password_reset_token(email: str) -> str | None:
    normalized_email = _normalize_email(email)
    user = User.query.filter_by(email=normalized_email, is_active=True).first()
    if user is None:
        return None

    now = datetime.now(timezone.utc)
    # Invalidate any previously unused tokens for this user
    PasswordResetToken.query.filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({"used_at": now})

    raw_token = secrets.token_urlsafe(32)
    expires_at = now + timedelta(
        minutes=int(current_app.config["PASSWORD_RESET_EXPIRES_MINUTES"])
    )
    record = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=expires_at,
    )
    db.session.add(record)
    db.session.commit()
    return raw_token


def reset_password_with_token(raw_token: str, new_password: str) -> None:
    token_hash = hash_token(raw_token)
    record = PasswordResetToken.query.filter_by(token_hash=token_hash).first()
    if record is None or record.used_at is not None:
        raise ApiError("Reset token is invalid or has already been used.", 400, "invalid_token")

    now = datetime.now(timezone.utc)
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        raise ApiError("Reset token has expired.", 400, "expired_token")

    user = db.session.get(User, record.user_id)
    if user is None or not user.is_active:
        raise ApiError("User account is unavailable.", 400, "invalid_token")

    user.password_hash = generate_password_hash(new_password)
    record.used_at = now
    db.session.commit()
