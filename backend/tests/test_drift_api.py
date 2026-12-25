import io


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_drift_compare_schema_history_and_isolation(client):
    h1 = _register_and_headers(client, "dr1@example.com", "Drift One")
    h2 = _register_and_headers(client, "dr2@example.com", "Drift Two")

    ref_rows = ["amount,region"] + [f"{100 + (i % 6)},{'North' if i < 20 else 'South'}" for i in range(30)]
    curr_rows = ["amount,region,extra"] + [f"{250 + (i % 6)},{'South' if i < 25 else 'North'},x" for i in range(30)]

    ref_id = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO("\n".join(ref_rows).encode()), "ref.csv"), "name": "Ref"},
        content_type="multipart/form-data",
    ).get_json()["data"]["dataset"]["id"]

    curr_id = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO("\n".join(curr_rows).encode()), "curr.csv"), "name": "Curr"},
        content_type="multipart/form-data",
    ).get_json()["data"]["dataset"]["id"]

    # Schema snapshot endpoint
    snap = client.get(f"/api/datasets/{ref_id}/schema", headers=h1)
    assert snap.status_code == 200
    assert len(snap.get_json()["data"]["schema"]["columns"]) == 2

    # Drift comparison
    comp = client.post(
        "/api/drift/compare",
        headers=h1,
        json={"reference_dataset_id": ref_id, "current_dataset_id": curr_id},
    )
    assert comp.status_code == 201
    assessment = comp.get_json()["data"]["assessment"]
    assert assessment["overall_status"] == "Significant Drift"
    assert len(assessment["schema_diff"]["added_columns"]) == 1

    # History endpoint
    hist = client.get("/api/drift/history", headers=h1)
    assert hist.status_code == 200
    assert len(hist.get_json()["data"]["items"]) == 1

    # Strict cross-user isolation
    assert client.get(f"/api/datasets/{ref_id}/schema", headers=h2).status_code == 404
    assert (
        client.post(
            "/api/drift/compare",
            headers=h2,
            json={"reference_dataset_id": ref_id, "current_dataset_id": curr_id},
        ).status_code
        == 404
    )
    assert client.get("/api/drift/history", headers=h2).get_json()["data"]["items"] == []
