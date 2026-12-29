import io


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_reports_json_csv_pdf_and_isolation(client):
    h1 = _register_and_headers(client, "rep1@example.com", "Rep One")
    h2 = _register_and_headers(client, "rep2@example.com", "Rep Two")

    csv_bytes = (
        b"id,amount,region\n"
        b"1,100,North\n"
        b"2,105,North\n"
        b"3,102,South\n"
        b"4,99,South\n"
        b"5,101,North\n"
        b"6,104,South\n"
        b"7,100,North\n"
        b"8,103,South\n"
        b"9,98,North\n"
        b"10,2000,South\n"
        b"11,,North\n"
    )
    ds_id = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(csv_bytes), "sales.csv"), "name": "Sales Report"},
        content_type="multipart/form-data",
    ).get_json()["data"]["dataset"]["id"]

    client.post(f"/api/datasets/{ds_id}/profile", headers=h1)
    client.post(f"/api/datasets/{ds_id}/quality", headers=h1, json={})
    client.post(
        f"/api/datasets/{ds_id}/rules",
        headers=h1,
        json={"column_name": "amount", "rule_type": "not_null", "severity": "Critical"},
    )
    client.post(f"/api/datasets/{ds_id}/validate", headers=h1)
    client.post(f"/api/datasets/{ds_id}/anomalies", headers=h1, json={"methods": ["iqr"]})

    # JSON preview
    rj = client.get(f"/api/reports/{ds_id}?format=json", headers=h1)
    assert rj.status_code == 200
    rep = rj.get_json()["data"]["report"]
    assert rep["dataset"]["name"] == "Sales Report"
    assert rep["quality_assessment"] is not None
    assert len(rep["issues"]) == 1
    assert len(rep["anomalies"]) >= 1
    assert len(rep["recommendations"]) >= 1

    # CSV download
    rc = client.get(f"/api/reports/{ds_id}?format=csv", headers=h1)
    assert rc.status_code == 200
    assert "text/csv" in rc.content_type
    assert b"Sales Report" in rc.data

    # PDF download (valid PDF header)
    rp = client.get(f"/api/reports/{ds_id}?format=pdf", headers=h1)
    assert rp.status_code == 200
    assert rp.content_type == "application/pdf"
    assert rp.data.startswith(b"%PDF-")

    # Notifications triggered by Critical rule violation
    notifs = client.get("/api/notifications", headers=h1).get_json()["data"]
    assert notifs["unread_count"] >= 1
    nid = notifs["items"][0]["id"]
    assert client.post(f"/api/notifications/{nid}/read", headers=h1).status_code == 200
    assert client.post("/api/notifications/read-all", headers=h1).status_code == 200
    assert client.get("/api/notifications", headers=h1).get_json()["data"]["unread_count"] == 0

    # Strict cross-user isolation
    assert client.get(f"/api/reports/{ds_id}?format=json", headers=h2).status_code == 404
    assert client.get(f"/api/reports/{ds_id}?format=pdf", headers=h2).status_code == 404
    assert client.post(f"/api/notifications/{nid}/read", headers=h2).status_code == 404
    assert client.get("/api/notifications", headers=h2).get_json()["data"]["items"] == []
