import io


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_anomaly_feedback_upsert_summary_and_isolation(client):
    h1 = _register_and_headers(client, "fb1@example.com", "FB One")
    h2 = _register_and_headers(client, "fb2@example.com", "FB Two")

    rows = [f"{i},{v}" for i, v in enumerate([10, 11, 10, 9, 10, 11, 10, 9, 10, 11, 500, 600], start=1)]
    csv_bytes = ("id,amount\n" + "\n".join(rows) + "\n").encode()
    ds_id = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(csv_bytes), "tx.csv"), "name": "TX"},
        content_type="multipart/form-data",
    ).get_json()["data"]["dataset"]["id"]

    client.post(f"/api/datasets/{ds_id}/anomalies", headers=h1, json={"methods": ["iqr"]})
    items = client.get(f"/api/datasets/{ds_id}/anomalies", headers=h1).get_json()["data"]["items"]
    assert len(items) >= 2
    a1, a2 = items[0]["id"], items[1]["id"]

    # Submit TP on a1, FP on a2
    assert (
        client.post(
            f"/api/anomalies/{a1}/feedback",
            headers=h1,
            json={"label": "true_positive", "comment": "Confirmed billing spike"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/anomalies/{a2}/feedback",
            headers=h1,
            json={"label": "false_positive"},
        ).status_code
        == 200
    )

    listed = client.get(f"/api/datasets/{ds_id}/anomalies", headers=h1).get_json()["data"]
    fb_sum = listed["summary"]["feedback_summary"]
    assert fb_sum["true_positive"] == 1
    assert fb_sum["false_positive"] == 1
    assert fb_sum["false_positive_rate"] == 50.0
    assert any(i["feedback"] and i["feedback"]["label"] == "true_positive" for i in listed["items"])

    # Upsert changes label cleanly
    client.post(
        f"/api/anomalies/{a2}/feedback",
        headers=h1,
        json={"label": "true_positive"},
    )
    fb_sum2 = client.get(f"/api/datasets/{ds_id}/anomalies", headers=h1).get_json()["data"]["summary"]["feedback_summary"]
    assert fb_sum2["true_positive"] == 2
    assert fb_sum2["false_positive"] == 0
    assert fb_sum2["false_positive_rate"] == 0.0

    # Strict user isolation
    assert (
        client.post(
            f"/api/anomalies/{a1}/feedback",
            headers=h2,
            json={"label": "false_positive"},
        ).status_code
        == 404
    )


def test_investigation_context_identifies_root_cause_and_related_issues(client):
    h1 = _register_and_headers(client, "inv@example.com", "Investigator")
    csv_bytes = b"id,amount\n1,\n2,-50\n3,100\n"
    ds_id = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(csv_bytes), "orders.csv"), "name": "Orders"},
        content_type="multipart/form-data",
    ).get_json()["data"]["dataset"]["id"]

    client.post(
        f"/api/datasets/{ds_id}/rules",
        headers=h1,
        json={"column_name": "amount", "rule_type": "not_null", "severity": "High"},
    )
    client.post(
        f"/api/datasets/{ds_id}/rules",
        headers=h1,
        json={"column_name": "amount", "rule_type": "min", "config": {"min_value": 0}, "severity": "Medium"},
    )
    client.post(f"/api/datasets/{ds_id}/validate", headers=h1)

    issues = client.get(f"/api/issues?dataset_id={ds_id}", headers=h1).get_json()["data"]
    assert len(issues) == 2

    nn_issue = next(i for i in issues if i["evidence"].get("rule_type") == "not_null")
    detail = client.get(f"/api/issues/{nn_issue['id']}", headers=h1).get_json()["data"]["issue"]
    ctx = detail["investigation"]
    assert ctx["root_cause_category"] == "missing_data"
    assert len(ctx["related_failed_rules"]) == 1
    assert "affected" in ctx["magnitude"]
