import io


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_dashboard_summary_and_issues_investigation_workflow(client):
    h1 = _register_and_headers(client, "d1@example.com", "Dash One")
    h2 = _register_and_headers(client, "d2@example.com", "Dash Two")

    # Empty dashboard returns honest null average_quality_score
    empty_dash = client.get("/api/dashboard/summary", headers=h1)
    assert empty_dash.status_code == 200
    assert empty_dash.get_json()["data"]["kpis"]["total_datasets"] == 0
    assert empty_dash.get_json()["data"]["kpis"]["average_quality_score"] is None

    # Upload dataset with missing value and outlier
    rows = [f"{i},{val}" for i, val in enumerate([10, 11, 10, 9, 10, 11, 10, 9, 10, 11, 500], start=1)]
    rows.append("12,")
    csv_bytes = ("id,amount\n" + "\n".join(rows) + "\n").encode()

    up = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(csv_bytes), "orders.csv"), "name": "Orders"},
        content_type="multipart/form-data",
    )
    ds_id = up.get_json()["data"]["dataset"]["id"]

    # Score quality, add rule & validate, detect anomalies
    assert client.post(f"/api/datasets/{ds_id}/quality", headers=h1, json={}).status_code == 200
    assert (
        client.post(
            f"/api/datasets/{ds_id}/rules",
            headers=h1,
            json={"column_name": "amount", "rule_type": "not_null", "severity": "High"},
        ).status_code
        == 201
    )
    assert client.post(f"/api/datasets/{ds_id}/validate", headers=h1).status_code == 200
    assert client.post(f"/api/datasets/{ds_id}/anomalies", headers=h1, json={}).status_code == 200

    # Dashboard shows live aggregated counts
    dash = client.get("/api/dashboard/summary", headers=h1).get_json()["data"]
    assert dash["kpis"]["total_datasets"] == 1
    assert dash["kpis"]["total_records"] == 12
    assert dash["kpis"]["average_quality_score"] is not None
    assert dash["kpis"]["open_issues_count"] == 1
    assert dash["kpis"]["critical_high_issues_count"] == 1
    assert dash["kpis"]["total_anomalies"] >= 1
    assert len(dash["quality_trends"]) == 1
    assert len(dash["recent_activity"]) >= 3

    # Issues list & filters
    listed = client.get("/api/issues?severity=High&status=Open", headers=h1)
    assert listed.status_code == 200
    issues = listed.get_json()["data"]
    assert len(issues) == 1
    issue_id = issues[0]["id"]

    # Issue detail includes deterministic suggested steps
    detail = client.get(f"/api/issues/{issue_id}", headers=h1).get_json()["data"]["issue"]
    assert detail["dataset_name"] == "Orders"
    assert len(detail["suggested_steps"]) >= 2

    # Update status & notes
    updated = client.patch(
        f"/api/issues/{issue_id}",
        headers=h1,
        json={"status": "Investigating", "notes": "Checking upstream ETL job."},
    )
    assert updated.status_code == 200
    u_issue = updated.get_json()["data"]["issue"]
    assert u_issue["status"] == "Investigating"
    assert u_issue["notes"] == "Checking upstream ETL job."

    # Resolve issue -> dashboard open count drops to 0
    assert client.patch(f"/api/issues/{issue_id}", headers=h1, json={"status": "Resolved"}).status_code == 200
    dash2 = client.get("/api/dashboard/summary", headers=h1).get_json()["data"]
    assert dash2["kpis"]["open_issues_count"] == 0

    # Strict cross-user isolation
    dash_other = client.get("/api/dashboard/summary", headers=h2).get_json()["data"]
    assert dash_other["kpis"]["total_datasets"] == 0
    assert client.get("/api/issues", headers=h2).get_json()["meta"]["total"] == 0
    assert client.get(f"/api/issues/{issue_id}", headers=h2).status_code == 404
    assert client.patch(f"/api/issues/{issue_id}", headers=h2, json={"status": "Ignored"}).status_code == 404
