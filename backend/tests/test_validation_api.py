import io


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_rules_crud_validation_run_autoresolve_and_isolation(client):
    h1 = _register_and_headers(client, "v1@example.com", "Val One")
    h2 = _register_and_headers(client, "v2@example.com", "Val Two")

    csv_bytes = (
        b"id,age,status,email\n"
        b"1,25,active,a@example.com\n"
        b"2,150,unknown,bad-email\n"
        b"2,30,active,b@example.com\n"
    )
    up = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(csv_bytes), "users.csv"), "name": "Users"},
        content_type="multipart/form-data",
    )
    ds_id = up.get_json()["data"]["dataset"]["id"]

    # Create invalid regex rejected
    bad_rule = client.post(
        f"/api/datasets/{ds_id}/rules",
        headers=h1,
        json={
            "column_name": "email",
            "rule_type": "regex",
            "config": {"pattern": "[unclosed"},
        },
    )
    assert bad_rule.status_code == 400

    # Create 3 valid rules
    r1 = client.post(
        f"/api/datasets/{ds_id}/rules",
        headers=h1,
        json={"column_name": "id", "rule_type": "unique", "severity": "Critical"},
    )
    assert r1.status_code == 201
    r1_id = r1.get_json()["data"]["rule"]["id"]

    r2 = client.post(
        f"/api/datasets/{ds_id}/rules",
        headers=h1,
        json={
            "column_name": "age",
            "rule_type": "range",
            "config": {"min_value": 18, "max_value": 100},
            "severity": "High",
        },
    )
    assert r2.status_code == 201
    r2_id = r2.get_json()["data"]["rule"]["id"]

    r3 = client.post(
        f"/api/datasets/{ds_id}/rules",
        headers=h1,
        json={
            "column_name": "status",
            "rule_type": "allowed_values",
            "config": {"values": ["active", "inactive"]},
            "severity": "Medium",
        },
    )
    assert r3.status_code == 201

    # Run validation -> all 3 fail and create QualityIssues
    run = client.post(f"/api/datasets/{ds_id}/validate", headers=h1)
    assert run.status_code == 200
    summary = run.get_json()["data"]
    assert summary["total_rules"] == 3
    assert summary["failed_count"] == 3
    assert summary["passed_count"] == 0

    issues = client.get(f"/api/datasets/{ds_id}/validation-results", headers=h1)
    assert issues.status_code == 200
    assert len(issues.get_json()["data"]["issues"]) == 3

    # Update age rule to allow 150 -> re-run should auto-resolve the Open issue for r2
    patched = client.patch(
        f"/api/datasets/{ds_id}/rules/{r2_id}",
        headers=h1,
        json={"config": {"min_value": 0, "max_value": 200}},
    )
    assert patched.status_code == 200
    run2 = client.post(f"/api/datasets/{ds_id}/validate", headers=h1)
    assert run2.get_json()["data"]["passed_count"] == 1
    assert run2.get_json()["data"]["failed_count"] == 2

    all_issues = client.get(f"/api/datasets/{ds_id}/validation-results", headers=h1).get_json()["data"]["issues"]
    resolved = [i for i in all_issues if i["rule_id"] == r2_id]
    assert resolved[0]["status"] == "Resolved"

    # Strict user isolation
    assert client.get(f"/api/datasets/{ds_id}/rules", headers=h2).status_code == 404
    assert client.post(f"/api/datasets/{ds_id}/validate", headers=h2).status_code == 404
    assert client.delete(f"/api/datasets/{ds_id}/rules/{r1_id}", headers=h2).status_code == 404

    # Delete rule works for owner
    assert client.delete(f"/api/datasets/{ds_id}/rules/{r1_id}", headers=h1).status_code == 200
    assert len(client.get(f"/api/datasets/{ds_id}/rules", headers=h1).get_json()["data"]["rules"]) == 2
