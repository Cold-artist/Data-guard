from app.extensions import db
from app.models.user import PasswordResetToken, User
from app.services.auth_service import create_password_reset_token


def test_register_success_and_password_hashed(client, app):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": "  NewUser@Example.com ",
            "password": "Password123",
            "full_name": "  New User  ",
        },
    )
    assert resp.status_code == 201
    data = resp.get_json()["data"]
    assert data["user"]["email"] == "newuser@example.com"
    assert data["user"]["full_name"] == "New User"
    assert "password_hash" not in data["user"]
    assert data["access_token"]
    assert data["refresh_token"]

    with app.app_context():
        user = User.query.filter_by(email="newuser@example.com").first()
        assert user is not None
        assert user.password_hash != "Password123"


def test_register_duplicate_email_rejected(client, auth_headers):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": "analyst@example.com",
            "password": "Password123",
            "full_name": "Duplicate",
        },
    )
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "email_exists"


def test_register_validation_errors(client):
    resp = client.post(
        "/api/auth/register",
        json={"email": "not-an-email", "password": "short", "full_name": " "},
    )
    assert resp.status_code == 400
    body = resp.get_json()
    assert body["error"]["code"] == "validation_error"
    assert "email" in body["error"]["details"]
    assert "password" in body["error"]["details"]
    assert "full_name" in body["error"]["details"]


def test_login_success_and_invalid_credentials(client, auth_headers):
    ok = client.post(
        "/api/auth/login",
        json={"email": "analyst@example.com", "password": "Password123"},
    )
    assert ok.status_code == 200
    assert ok.get_json()["data"]["access_token"]

    bad = client.post(
        "/api/auth/login",
        json={"email": "analyst@example.com", "password": "WrongPassword1"},
    )
    assert bad.status_code == 401
    assert bad.get_json()["error"]["code"] == "invalid_credentials"


def test_protected_endpoint_requires_token(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401
    assert resp.get_json()["error"]["code"] == "unauthorized"


def test_me_get_and_patch_profile(client, auth_headers):
    me = client.get("/api/auth/me", headers=auth_headers)
    assert me.status_code == 200
    assert me.get_json()["data"]["user"]["email"] == "analyst@example.com"

    patched = client.patch(
        "/api/auth/me",
        headers=auth_headers,
        json={"full_name": "Updated Name"},
    )
    assert patched.status_code == 200
    assert patched.get_json()["data"]["user"]["full_name"] == "Updated Name"


def test_refresh_and_logout_revoke_tokens(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "session@example.com",
            "password": "Password123",
            "full_name": "Session User",
        },
    )
    tokens = reg.get_json()["data"]
    access = tokens["access_token"]
    refresh = tokens["refresh_token"]

    # Refresh issues a new access token
    refreshed = client.post(
        "/api/auth/refresh",
        headers={"Authorization": f"Bearer {refresh}"},
    )
    assert refreshed.status_code == 200
    assert refreshed.get_json()["data"]["access_token"]

    # Logout revokes the access token immediately
    logout_resp = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {access}"},
    )
    assert logout_resp.status_code == 200

    after_logout = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {access}"},
    )
    assert after_logout.status_code == 401
    assert after_logout.get_json()["error"]["code"] == "token_revoked"


def test_change_password(client, auth_headers):
    wrong = client.post(
        "/api/auth/change-password",
        headers=auth_headers,
        json={"current_password": "Wrong123", "new_password": "NewPassword456"},
    )
    assert wrong.status_code == 400

    same = client.post(
        "/api/auth/change-password",
        headers=auth_headers,
        json={"current_password": "Password123", "new_password": "Password123"},
    )
    assert same.status_code == 400

    ok = client.post(
        "/api/auth/change-password",
        headers=auth_headers,
        json={"current_password": "Password123", "new_password": "NewPassword456"},
    )
    assert ok.status_code == 200

    old_login = client.post(
        "/api/auth/login",
        json={"email": "analyst@example.com", "password": "Password123"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/auth/login",
        json={"email": "analyst@example.com", "password": "NewPassword456"},
    )
    assert new_login.status_code == 200


def test_password_reset_flow_and_non_enumeration(client, app, auth_headers):
    unknown = client.post(
        "/api/auth/password-reset/request",
        json={"email": "ghost@example.com"},
    )
    assert unknown.status_code == 200
    assert unknown.get_json()["data"]["email_delivery"] == "not_configured"
    assert "dev_reset_token" not in unknown.get_json()["data"]

    with app.app_context():
        raw_token = create_password_reset_token("analyst@example.com")
        assert raw_token is not None
        # Token is stored hashed, never plaintext
        assert PasswordResetToken.query.filter_by(token_hash=raw_token).first() is None

    confirm = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "ResetPassword99"},
    )
    assert confirm.status_code == 200

    # Reusing the same token must fail
    reuse = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "AnotherPassword99"},
    )
    assert reuse.status_code == 400

    login_resp = client.post(
        "/api/auth/login",
        json={"email": "analyst@example.com", "password": "ResetPassword99"},
    )
    assert login_resp.status_code == 200


def test_user_isolation_profile_updates(client):
    u1 = client.post(
        "/api/auth/register",
        json={"email": "u1@example.com", "password": "Password123", "full_name": "User One"},
    ).get_json()["data"]["access_token"]
    u2 = client.post(
        "/api/auth/register",
        json={"email": "u2@example.com", "password": "Password123", "full_name": "User Two"},
    ).get_json()["data"]["access_token"]

    client.patch(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {u1}"},
        json={"full_name": "User One Renamed"},
    )
    u2_me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {u2}"},
    ).get_json()["data"]["user"]
    assert u2_me["full_name"] == "User Two"
    assert u2_me["email"] == "u2@example.com"


def test_production_config_rejects_default_secrets(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    import pytest
    from app import create_app

    with pytest.raises(RuntimeError):
        create_app("production")
