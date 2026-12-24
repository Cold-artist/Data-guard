import io


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_quality_assessment_lifecycle_history_and_isolation(client):
    h1 = _register_and_headers(client, "q1@example.com", "Quality User One")
    h2 = _register_and_headers(client, "q2@example.com", "Quality User Two")

    csv_bytes = (
        b"email,city,amount\n"
        b"a@x.com,Pune,100\n"
        b"b@x.com,pune,200\n"
        b",Delhi,300\n"
        b"a@x.com,Pune,100\n"
    )
    up = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(csv_bytes), "customers.csv"), "name": "Customers"},
        content_type="multipart/form-data",
    )
    ds_id = up.get_json()["data"]["dataset"]["id"]

    # Before running, computed=False
    before = client.get(f"/api/datasets/{ds_id}/quality", headers=h1)
    assert before.status_code == 200
    assert before.get_json()["data"]["computed"] is False

    # Run profiling first so dataset_columns exist for persistent column weights
    assert client.post(f"/api/datasets/{ds_id}/profile", headers=h1).status_code == 200

    # Run quality assessment (default equal weights; no datetime col -> timeliness unavailable)
    run1 = client.post(f"/api/datasets/{ds_id}/quality", headers=h1, json={})
    assert run1.status_code == 200
    d1 = run1.get_json()["data"]
    assert d1["computed"] is True
    assert d1["assessment"]["dimensions"]["timeliness"]["available"] is False
    assert d1["assessment"]["available_dimensions_count"] == 4
    assert len(d1["history"]) == 1

    # Persist column importance weights & re-run with custom dimension weights
    patch_w = client.patch(
        f"/api/datasets/{ds_id}/quality/column-weights",
        headers=h1,
        json={"column_weights": {"email": 5.0, "city": 1.0, "amount": 1.0}},
    )
    assert patch_w.status_code == 200
    assert patch_w.get_json()["data"]["column_weights"]["email"] == 5.0

    run2 = client.post(
        f"/api/datasets/{ds_id}/quality",
        headers=h1,
        json={
            "weights": {
                "completeness": 5.0,
                "uniqueness": 1.0,
                "validity": 1.0,
                "consistency": 1.0,
                "timeliness": 1.0,
            }
        },
    )
    assert run2.status_code == 200
    d2 = run2.get_json()["data"]
    assert len(d2["history"]) == 2
    assert d2["assessment"]["overall_score"] != d1["assessment"]["overall_score"]

    # Reject all-zero dimension weights
    bad = client.post(
        f"/api/datasets/{ds_id}/quality",
        headers=h1,
        json={
            "weights": {
                "completeness": 0,
                "uniqueness": 0,
                "validity": 0,
                "consistency": 0,
                "timeliness": 0,
            }
        },
    )
    assert bad.status_code == 400

    # Strict user isolation
    assert client.get(f"/api/datasets/{ds_id}/quality", headers=h2).status_code == 404
    assert client.post(f"/api/datasets/{ds_id}/quality", headers=h2, json={}).status_code == 404
