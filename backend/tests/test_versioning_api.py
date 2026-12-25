import io


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_upload_new_version_schema_issue_and_comparison(client):
    h1 = _register_and_headers(client, "ver1@example.com", "Ver One")
    h2 = _register_and_headers(client, "ver2@example.com", "Ver Two")

    v1_bytes = b"id,amount,region\n1,100,North\n2,200,South\n3,300,North\n"
    up = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(v1_bytes), "sales_v1.csv"), "name": "Sales"},
        content_type="multipart/form-data",
    )
    assert up.status_code == 201
    ds = up.get_json()["data"]["dataset"]
    ds_id = ds["id"]
    v1_id = ds["current_version_id"]

    # Score v1 & add validation rule
    assert client.post(f"/api/datasets/{ds_id}/quality", headers=h1, json={}).status_code == 200
    assert (
        client.post(
            f"/api/datasets/{ds_id}/rules",
            headers=h1,
            json={"column_name": "amount", "rule_type": "min", "config": {"min_value": 50}, "severity": "High"},
        ).status_code
        == 201
    )

    # Upload v2 with removed column, added column, extra row, and value violating rule
    v2_bytes = b"id,amount,channel\n1,10,web\n2,200,app\n3,300,web\n4,400,store\n"
    up2 = client.post(
        f"/api/datasets/{ds_id}/versions",
        headers=h1,
        data={"file": (io.BytesIO(v2_bytes), "sales_v2.csv")},
        content_type="multipart/form-data",
    )
    assert up2.status_code == 201
    v2_payload = up2.get_json()["data"]
    assert v2_payload["version"]["version_number"] == 2
    v2_id = v2_payload["version"]["id"]
    assert v2_payload["dataset"]["current_version_id"] == v2_id
    assert v2_payload["schema_diff"]["has_breaking_changes"] is True

    # Score & validate v2
    assert client.post(f"/api/datasets/{ds_id}/quality?version_id={v2_id}", headers=h1, json={}).status_code == 200
    assert client.post(f"/api/datasets/{ds_id}/validate?version_id={v2_id}", headers=h1).status_code == 200

    # Schema change issue automatically recorded in /api/issues
    issues = client.get(f"/api/issues?dataset_id={ds_id}&category=schema_change", headers=h1).get_json()["data"]
    assert len(issues) == 1
    assert issues[0]["severity"] == "High"

    # Side-by-side version comparison
    comp_resp = client.get(
        f"/api/datasets/{ds_id}/compare?base_version_id={v1_id}&target_version_id={v2_id}",
        headers=h1,
    )
    assert comp_resp.status_code == 200
    comp = comp_resp.get_json()["data"]["comparison"]
    assert comp["deltas"]["row_count"] == 1
    assert comp["deltas"]["col_count"] == 0
    assert comp["deltas"]["overall_score"] is not None
    assert [c["name"] for c in comp["schema_diff"]["added_columns"]] == ["channel"]
    assert [c["name"] for c in comp["schema_diff"]["removed_columns"]] == ["region"]
    assert len(comp["issues"]["new_issues"]) >= 1

    # Strict cross-user isolation
    assert (
        client.post(
            f"/api/datasets/{ds_id}/versions",
            headers=h2,
            data={"file": (io.BytesIO(v2_bytes), "hijack.csv")},
            content_type="multipart/form-data",
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/datasets/{ds_id}/compare?base_version_id={v1_id}&target_version_id={v2_id}",
            headers=h2,
        ).status_code
        == 404
    )
