import io


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_profile_lifecycle_and_user_isolation(client):
    h1 = _register_and_headers(client, "prof1@example.com", "Profiler One")
    h2 = _register_and_headers(client, "prof2@example.com", "Profiler Two")

    csv_bytes = (
        b"order_id,amount,region,order_date\n"
        b"1,100.5,North,2026-01-10\n"
        b"2,250.0,South,2026-01-12\n"
        b"3,,North,2026-02-01\n"
        b"1,100.5,North,2026-01-10\n"
    )
    up = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(csv_bytes), "orders.csv"), "name": "Orders"},
        content_type="multipart/form-data",
    )
    ds_id = up.get_json()["data"]["dataset"]["id"]

    # Before running, GET reports computed=False cleanly
    before = client.get(f"/api/datasets/{ds_id}/profile", headers=h1)
    assert before.status_code == 200
    assert before.get_json()["data"]["computed"] is False

    # Trigger profiling
    run = client.post(f"/api/datasets/{ds_id}/profile", headers=h1)
    assert run.status_code == 200
    pdata = run.get_json()["data"]
    assert pdata["computed"] is True
    assert pdata["overview"]["row_count"] == 4
    assert pdata["overview"]["col_count"] == 4
    assert pdata["overview"]["duplicate_row_count"] == 1
    assert pdata["overview"]["missing_cell_count"] == 1
    assert len(pdata["columns"]) == 4

    # Subsequent GET returns persisted profile
    after = client.get(f"/api/datasets/{ds_id}/profile", headers=h1)
    assert after.status_code == 200
    assert after.get_json()["data"]["computed"] is True
    assert after.get_json()["data"]["overview"]["id"] == pdata["overview"]["id"]

    # Other user is blocked (404)
    assert client.get(f"/api/datasets/{ds_id}/profile", headers=h2).status_code == 404
    assert client.post(f"/api/datasets/{ds_id}/profile", headers=h2).status_code == 404
