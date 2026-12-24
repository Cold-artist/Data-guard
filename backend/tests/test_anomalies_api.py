import io


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_anomalies_run_filter_rerun_and_user_isolation(client):
    h1 = _register_and_headers(client, "an1@example.com", "Anom One")
    h2 = _register_and_headers(client, "an2@example.com", "Anom Two")

    rows = [f"{i},{val}" for i, val in enumerate([10, 11, 10, 9, 10, 11, 10, 9, 10, 11, 10, 9, 10, 11, 500], start=1)]
    csv_bytes = ("id,amount\n" + "\n".join(rows) + "\n").encode()

    up = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(csv_bytes), "tx.csv"), "name": "Transactions"},
        content_type="multipart/form-data",
    )
    ds_id = up.get_json()["data"]["dataset"]["id"]

    # Run detection
    run = client.post(
        f"/api/datasets/{ds_id}/anomalies",
        headers=h1,
        json={"methods": ["iqr", "zscore"], "iqr_multiplier": 1.5, "z_threshold": 3.0},
    )
    assert run.status_code == 200
    rdata = run.get_json()["data"]
    assert rdata["detected_count"] >= 2
    assert rdata["summary"]["total"] == rdata["detected_count"]

    # Filter by method
    only_iqr = client.get(f"/api/datasets/{ds_id}/anomalies?method=iqr", headers=h1)
    assert only_iqr.status_code == 200
    items = only_iqr.get_json()["data"]["items"]
    assert len(items) >= 1
    assert all(i["method"] == "iqr" for i in items)
    assert all(i["is_rule_violation"] is False for i in items)

    # Re-running replaces previous results for that method without duplicating
    rerun = client.post(
        f"/api/datasets/{ds_id}/anomalies",
        headers=h1,
        json={"methods": ["iqr"], "iqr_multiplier": 1.5},
    )
    assert rerun.status_code == 200
    after_iqr = client.get(f"/api/datasets/{ds_id}/anomalies?method=iqr", headers=h1).get_json()["data"]["items"]
    assert len(after_iqr) == len(items)

    # Strict user isolation
    assert client.get(f"/api/datasets/{ds_id}/anomalies", headers=h2).status_code == 404
    assert client.post(f"/api/datasets/{ds_id}/anomalies", headers=h2, json={}).status_code == 404
