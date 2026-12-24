import io
import json

import pandas as pd
import pytest

from app.engine.loader import (
    DatasetLoadError,
    build_preview,
    extract_schema_summary,
    load_dataframe,
    normalize_extension,
)
from app.services.storage_service import LocalStorageBackend, StorageError


def test_normalize_extension():
    assert normalize_extension("sales.CSV") == "csv"
    assert normalize_extension("report.xlsx") == "xlsx"
    assert normalize_extension("events.json") == "json"
    with pytest.raises(DatasetLoadError):
        normalize_extension("archive.zip")
    with pytest.raises(DatasetLoadError):
        normalize_extension("no_extension")


def test_load_csv_xlsx_and_json(tmp_path):
    # CSV
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text("id,amount,active,created\n1,10.5,true,2026-01-01\n2,,false,2026-01-02\n")
    df_csv = load_dataframe(csv_path, "csv")
    assert df_csv.shape == (2, 4)
    schema = {c["name"]: c["inferred_type"] for c in extract_schema_summary(df_csv)}
    assert schema["id"] == "integer"
    assert schema["amount"] == "float"
    assert schema["active"] == "boolean"
    assert schema["created"] == "datetime"

    preview = build_preview(df_csv, page=1, per_page=1)
    assert preview["total_rows"] == 2
    assert preview["total_pages"] == 2
    assert len(preview["rows"]) == 1
    assert preview["rows"][0]["_row_number"] == 1

    preview_p2 = build_preview(df_csv, page=2, per_page=1)
    assert preview_p2["rows"][0]["amount"] is None

    # XLSX
    xlsx_path = tmp_path / "sample.xlsx"
    pd.DataFrame({"city": ["NYC", "LA"], "rev": [100, 200]}).to_excel(
        xlsx_path, index=False, engine="openpyxl"
    )
    df_xlsx = load_dataframe(xlsx_path, "xlsx")
    assert df_xlsx.shape == (2, 2)

    # JSON array
    json_path = tmp_path / "sample.json"
    json_path.write_text(json.dumps([{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]))
    df_json = load_dataframe(json_path, "json")
    assert df_json.shape == (2, 2)

    # JSONL
    jsonl_path = tmp_path / "sample_lines.json"
    jsonl_path.write_text('{"a": 1}\n{"a": 2}\n')
    df_jsonl = load_dataframe(jsonl_path, "json")
    assert df_jsonl.shape == (2, 1)


def test_load_rejects_empty_and_corrupt_files(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_bytes(b"")
    with pytest.raises(DatasetLoadError):
        load_dataframe(empty, "csv")

    header_only = tmp_path / "header.csv"
    header_only.write_text("col_a,col_b\n")
    with pytest.raises(DatasetLoadError):
        load_dataframe(header_only, "csv")

    corrupt_xlsx = tmp_path / "bad.xlsx"
    corrupt_xlsx.write_bytes(b"not an excel file")
    with pytest.raises(DatasetLoadError):
        load_dataframe(corrupt_xlsx, "xlsx")


def test_storage_prevents_path_traversal(tmp_path):
    storage = LocalStorageBackend(tmp_path / "root")
    key, size, checksum = storage.save(io.BytesIO(b"a,b\n1,2\n"), "u1", "d1", 1, "csv")
    assert size > 0
    assert len(checksum) == 64
    assert storage.resolve_path(key).is_file()

    with pytest.raises(StorageError):
        storage.resolve_path("../../etc/passwd")
    with pytest.raises(StorageError):
        storage.resolve_path("/abs/path.csv")
