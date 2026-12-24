import pytest

from app import create_app
from app.extensions import db


@pytest.fixture()
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_headers(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": "analyst@example.com",
            "password": "Password123",
            "full_name": "Test Analyst",
        },
    )
    assert resp.status_code == 201
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
