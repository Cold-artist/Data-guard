from flask import Blueprint, current_app, request
from flask_jwt_extended import get_jwt, jwt_required

from app.schemas.auth import (
    ChangePasswordSchema,
    LoginSchema,
    PasswordResetConfirmSchema,
    PasswordResetRequestSchema,
    RegisterSchema,
    UpdateProfileSchema,
)
from app.services.auth_service import (
    authenticate_user,
    change_password,
    create_password_reset_token,
    refresh_access_token,
    register_user,
    reset_password_with_token,
    revoke_token,
    update_profile,
)
from app.utils.auth import get_current_user
from app.utils.errors import ApiError
from app.utils.responses import success_response

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

register_schema = RegisterSchema()
login_schema = LoginSchema()
update_profile_schema = UpdateProfileSchema()
change_password_schema = ChangePasswordSchema()
reset_request_schema = PasswordResetRequestSchema()
reset_confirm_schema = PasswordResetConfirmSchema()


def _get_json_body() -> dict:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be valid JSON.", 400, "invalid_json")
    return payload


@auth_bp.post("/register")
def register():
    data = register_schema.load(_get_json_body())
    user, tokens = register_user(
        email=data["email"],
        password=data["password"],
        full_name=data["full_name"],
    )
    return success_response({"user": user.to_dict(), **tokens}, status_code=201)


@auth_bp.post("/login")
def login():
    data = login_schema.load(_get_json_body())
    user, tokens = authenticate_user(
        email=data["email"],
        password=data["password"],
    )
    return success_response({"user": user.to_dict(), **tokens})


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    user = get_current_user()
    token_data = refresh_access_token(user)
    return success_response(token_data)


@auth_bp.post("/logout")
@jwt_required(verify_type=False)
def logout():
    claims = get_jwt()
    revoke_token(
        jti=claims.get("jti", ""),
        token_type=claims.get("type", "access"),
        user_id=claims.get("sub"),
        exp_timestamp=int(claims.get("exp", 0)),
    )
    return success_response({"message": "Successfully logged out."})


@auth_bp.get("/me")
@jwt_required()
def get_me():
    user = get_current_user()
    return success_response({"user": user.to_dict()})


@auth_bp.patch("/me")
@jwt_required()
def patch_me():
    user = get_current_user()
    data = update_profile_schema.load(_get_json_body())
    updated = update_profile(user, full_name=data["full_name"])
    return success_response({"user": updated.to_dict()})


@auth_bp.post("/change-password")
@jwt_required()
def post_change_password():
    user = get_current_user()
    data = change_password_schema.load(_get_json_body())
    change_password(
        user=user,
        current_password=data["current_password"],
        new_password=data["new_password"],
    )
    return success_response({"message": "Password updated successfully."})


@auth_bp.post("/password-reset/request")
def request_password_reset():
    data = reset_request_schema.load(_get_json_body())
    raw_token = create_password_reset_token(email=data["email"])

    # Avoid account enumeration: always return the same generic message.
    response_data = {
        "message": (
            "If an account exists for that email, password reset instructions have been created."
        ),
        "email_delivery": "not_configured",
    }
    if raw_token and current_app.config.get("EXPOSE_RESET_TOKEN_FOR_DEV"):
        response_data["dev_reset_token"] = raw_token
    return success_response(response_data)


@auth_bp.post("/password-reset/confirm")
def confirm_password_reset():
    data = reset_confirm_schema.load(_get_json_body())
    reset_password_with_token(
        raw_token=data["token"],
        new_password=data["new_password"],
    )
    return success_response({"message": "Password has been reset. You can now sign in."})
