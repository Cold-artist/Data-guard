import numpy as np
import pandas as pd

from app.engine.drift import compare_dataframes


def test_identical_datasets_report_no_drift_and_no_schema_change():
    rng = np.random.default_rng(7)
    df = pd.DataFrame(
        {
            "amount": rng.normal(100, 10, 100),
            "region": ["North"] * 50 + ["South"] * 50,
        }
    )
    res = compare_dataframes(df, df.copy())
    assert res["overall_status"] == "No Drift"
    assert res["drifted_columns_count"] == 0
    assert res["schema_diff"]["has_changes"] is False
    cols = {c["column"]: c for c in res["columns"]}
    assert cols["amount"]["psi"] == 0.0
    assert cols["amount"]["ks_stat"] == 0.0
    assert cols["region"]["psi"] == 0.0


def test_detects_numeric_drift_categorical_drift_and_schema_changes():
    rng = np.random.default_rng(11)
    ref = pd.DataFrame(
        {
            "amount": rng.normal(100, 10, 120),
            "region": ["North"] * 90 + ["South"] * 30,
            "customer_id": [1, 2, 3, 4] * 30,
            "legacy_col": [1] * 120,
            "note": ["ok"] * 120,
        }
    )
    curr = pd.DataFrame(
        {
            "amount": rng.normal(180, 15, 120),  # strong drift
            "region": ["North"] * 20 + ["South"] * 100,  # strong categorical shift
            "customer_id": [f"C-{i}" for i in range(120)],  # type change int -> string
            "new_col": [True] * 120,  # added column
            "note": [None] * 60 + ["ok"] * 60,  # 50% nullability shift
        }
    )

    res = compare_dataframes(ref, curr, nullability_shift_threshold=10.0)
    assert res["overall_status"] == "Significant Drift"
    sd = res["schema_diff"]
    assert sd["has_breaking_changes"] is True
    assert [c["name"] for c in sd["added_columns"]] == ["new_col"]
    assert [c["name"] for c in sd["removed_columns"]] == ["legacy_col"]
    assert any(t["column"] == "customer_id" for t in sd["type_changes"])
    assert any(n["column"] == "note" and n["delta_pct"] == 50.0 for n in sd["nullability_shifts"])

    cols = {c["column"]: c for c in res["columns"]}
    assert cols["amount"]["status"] == "Significant Drift"
    assert cols["amount"]["psi"] >= 0.2
    assert cols["amount"]["ks_stat"] > 0.5
    assert len(cols["amount"]["distribution"]) >= 2

    assert cols["region"]["status"] == "Significant Drift"
    assert cols["region"]["chi2_stat"] is not None
    assert cols["region"]["p_value"] < 0.01

    assert cols["customer_id"]["status"] == "Type Mismatch"


def test_small_sample_skipped_honestly():
    df = pd.DataFrame({"x": [1, 2, 3, 4, 5]})
    res = compare_dataframes(df, df.copy())
    assert res["evaluated_columns_count"] == 0
    assert res["columns"][0]["status"] == "Skipped"
