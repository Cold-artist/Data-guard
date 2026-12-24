import io
import json
from pathlib import Path

import pandas as pd


def _register_and_headers(client, email: str, name: str):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    assert resp.status_code == 201
    token = resp.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_upload_csv_preview_download_update_delete(client, app):
    headers = _register_and_headers(client, "owner@example.com", "Owner User")
    csv_bytes = b"id,name,score\n1,Alice,95.5\n2,Bob,\n3,Carol,88.0\n"

    upload = client.post(
        "/api/datasets",
        headers=headers,
        data={
            "file": (io.BytesIO(csv_bytes), "students.csv"),
            "name": "Student Scores",
            "description": "Term 1 dataset",
        },
        content_type="multipart/form-data",
    )
    assert upload.status_code == 201
    ds = upload.get_json()["data"]["dataset"]
    dataset_id = ds["id"]
    assert ds["name"] == "Student Scores"
    assert ds["latest_version"]["file_format"] == "csv"
    assert ds["latest_version"]["row_count"] == 3
    assert ds["latest_version"]["col_count"] == 3
    assert "storage_key" not in ds["latest_version"]

    # Confirm raw file exists on disk outside DB
    storage_root = Path(app.config["STORAGE_LOCAL_PATH"])
    stored_files = list(storage_root.rglob("*.csv"))
    assert len(stored_files) == 1
    assert stored_files[0].read_bytes() == csv_bytes

    # List & search
    listed = client.get("/api/datasets?search=student&format=csv", headers=headers)
    assert listed.status_code == 200
    assert listed.get_json()["meta"]["total"] == 1
    assert listed.get_json()["data"][0]["id"] == dataset_id

    # Preview pagination & null handling
    preview = client.get(f"/api/datasets/{dataset_id}/preview?page=1&per_page=2", headers=headers)
    assert preview.status_code == 200
    pdata = preview.get_json()["data"]
    assert pdata["total_rows"] == 3
    assert pdata["total_pages"] == 2
    assert pdata["rows"][1]["score"] is None

    # Versions endpoint
    versions = client.get(f"/api/datasets/{dataset_id}/versions", headers=headers)
    assert versions.status_code == 200
    assert len(versions.get_json()["data"]["versions"]) == 1

    # Update metadata
    patched = client.patch(
        f"/api/datasets/{dataset_id}",
        headers=headers,
        json={"name": "Student Scores Q1", "description": "Updated"},
    )
    assert patched.status_code == 200
    assert patched.get_json()["data"]["dataset"]["name"] == "Student Scores Q1"

    # Download original file
    dl = client.get(f"/api/datasets/{dataset_id}/download", headers=headers)
    assert dl.status_code == 200
    assert dl.data == csv_bytes
    dl.close()

    # Soft delete
    deleted = client.delete(f"/api/datasets/{dataset_id}", headers=headers)
    assert deleted.status_code == 200
    after_list = client.get("/api/datasets", headers=headers)
    assert after_list.get_json()["meta"]["total"] == 0
    assert client.get(f"/api/datasets/{dataset_id}", headers=headers).status_code == 404


def test_upload_xlsx_and_json(client, auth_headers):
    xlsx_buf = io.BytesIO()
    pd.DataFrame({"product": ["A", "B"], "price": [12.5, 19.0]}).to_excel(
        xlsx_buf, index=False, engine="openpyxl"
    )
    xlsx_buf.seek(0)
    up_xlsx = client.post(
        "/api/datasets",
        headers=auth_headers,
        data={"file": (xlsx_buf, "products.xlsx")},
        content_type="multipart/form-data",
    )
    assert up_xlsx.status_code == 201
    assert up_xlsx.get_json()["data"]["dataset"]["latest_version"]["file_format"] == "xlsx"

    json_bytes = json.dumps([{"city": "Pune", "temp": 31}, {"city": "Delhi", "temp": 38}]).encode()
    up_json = client.post(
        "/api/datasets",
        headers=auth_headers,
        data={"file": (io.BytesIO(json_bytes), "weather.json")},
        content_type="multipart/form-data",
    )
    assert up_json.status_code == 201
    assert up_json.get_json()["data"]["dataset"]["latest_version"]["row_count"] == 2


def test_upload_validation_rejects_bad_files(client, auth_headers):
    assert client.post("/api/datasets", headers=auth_headers).status_code == 400

    bad_ext = client.post(
        "/api/datasets",
        headers=auth_headers,
        data={"file": (io.BytesIO(b"hello"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert bad_ext.status_code == 400
    assert bad_ext.get_json()["error"]["code"] == "unsupported_format"

    empty = client.post(
        "/api/datasets",
        headers=auth_headers,
        data={"file": (io.BytesIO(b""), "empty.csv")},
        content_type="multipart/form-data",
    )
    assert empty.status_code == 400
    assert empty.get_json()["error"]["code"] == "empty_file"

    corrupt = client.post(
        "/api/datasets",
        headers=auth_headers,
        data={"file": (io.BytesIO(b"not valid json {{{{"), "broken.json")},
        content_type="multipart/form-data",
    )
    assert corrupt.status_code == 400
    assert corrupt.get_json()["error"]["code"] == "invalid_dataset_file"


def test_strict_user_isolation_on_datasets(client):
    h1 = _register_and_headers(client, "alice@example.com", "Alice")
    h2 = _register_and_headers(client, "bob@example.com", "Bob")

    up = client.post(
        "/api/datasets",
        headers=h1,
        data={"file": (io.BytesIO(b"x,y\n1,2\n"), "private.csv"), "name": "Alice Private"},
        content_type="multipart/form-data",
    )
    ds_id = up.get_json()["data"]["dataset"]["id"]

    # Bob cannot see, read, preview, download, update, or delete Alice's dataset
    assert client.get("/api/datasets", headers=h2).get_json()["meta"]["total"] == 0
    assert client.get(f"/api/datasets/{ds_id}", headers=h2).status_code == 404
    assert client.get(f"/api/datasets/{ds_id}/preview", headers=h2).status_code == 404
    assert client.get(f"/api/datasets/{ds_id}/download", headers=h2).status_code == 404
    assert client.patch(f"/api/datasets/{ds_id}", headers=h2, json={"name": "Hijack"}).status_code == 404
    assert client.delete(f"/api/datasets/{ds_id}", headers=h2).status_code == 404


def test_datasets_require_auth(client):
    assert client.get("/api/datasets").status_code == 401
