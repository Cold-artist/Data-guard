import io

import numpy as np
import pandas as pd

from app.engine.anomalies import detect_statistical_anomalies


def test_isoforest_synthetic_anomaly_injection_metrics():
    rng = np.random.default_rng(42)
    n_normal = 190
    n_anom = 10

    normal_x = rng.normal(loc=100, scale=5, size=n_normal)
    normal_y = rng.normal(loc=10, scale=1, size=n_normal)
    # Inject clear multivariate outliers with one missing value to verify imputation
    anom_x = np.array([220, 230, -20, 210, 250, -30, 240, 215, -25, 235], dtype=float)
    anom_y = np.array([35, 38, -15, 32, 40, -18, 36, 33, -12, 39], dtype=float)

    x = np.concatenate([normal_x, anom_x])
    y = np.concatenate([normal_y, anom_y])
    x[5] = np.nan  # test missing-value imputation

    df = pd.DataFrame(
        {
            "revenue": x,
            "units": y,
            "const_col": [1.0] * (n_normal + n_anom),
            "region": ["North" if i % 2 == 0 else "South" for i in range(n_normal + n_anom)],
        }
    )
    true_anom_rows = set(range(n_normal + 1, n_normal + n_anom + 1))

    res = detect_statistical_anomalies(
        df,
        methods=["isoforest"],
        contamination=0.05,
        include_categorical_features=True,
    )
    diag = res["ml_diagnostics"]
    assert "const_col" not in diag["numeric_features"]
    assert "revenue" in diag["numeric_features"]
    assert "region" in diag["categorical_features"]
    assert "median_imputation" in diag["preprocessing"]
    assert "standard_scaling" in diag["preprocessing"]
    assert "one_hot_encoding" in diag["preprocessing"]

    pred_rows = {a["row_ref"] for a in res["anomalies"]}
    tp = len(pred_rows & true_anom_rows)
    fp = len(pred_rows - true_anom_rows)
    fn = len(true_anom_rows - pred_rows)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    fpr = fp / n_normal

    assert precision >= 0.8
    assert recall >= 0.8
    assert f1 >= 0.8
    assert fpr <= 0.05


def test_isoforest_skips_small_dataset():
    df = pd.DataFrame({"a": list(range(15)), "b": list(range(15, 30))})
    res = detect_statistical_anomalies(df, methods=["isoforest"])
    assert res["anomalies"] == []
    assert "skipped_reason" in res["ml_diagnostics"]
    assert any(s["method"] == "isoforest" for s in res["skipped"])


def test_categorical_rare_detection_and_high_cardinality_skip():
    cats = ["North"] * 49 + ["South"] * 50 + ["Unknown_Typo"]
    ids = [f"id_{i}" for i in range(100)]
    df = pd.DataFrame({"region": cats, "unique_id": ids})

    res = detect_statistical_anomalies(df, methods=["categorical"], rare_threshold=0.02)
    hits = res["anomalies"]
    assert len(hits) == 1
    assert hits[0]["column_name"] == "region"
    assert hits[0]["detected_value"] == "Unknown_Typo"
    assert hits[0]["row_ref"] == 100
    assert any(s["column"] == "unique_id" and s["method"] == "categorical" for s in res["skipped"])


def test_api_runs_isoforest_and_categorical(client, auth_headers):
    rows = [f"{i},{100 + (i % 5)},{10 + (i % 3)},Normal" for i in range(1, 59)]
    rows.append("59,900,90,RareCat")
    rows.append("60,950,95,Normal")
    csv_bytes = ("id,amount,qty,category\n" + "\n".join(rows) + "\n").encode()

    up = client.post(
        "/api/datasets",
        headers=auth_headers,
        data={"file": (io.BytesIO(csv_bytes), "ml_demo.csv"), "name": "ML Demo"},
        content_type="multipart/form-data",
    )
    ds_id = up.get_json()["data"]["dataset"]["id"]

    run = client.post(
        f"/api/datasets/{ds_id}/anomalies",
        headers=auth_headers,
        json={
            "methods": ["isoforest", "categorical"],
            "contamination": 0.05,
            "rare_threshold": 0.03,
        },
    )
    assert run.status_code == 200
    data = run.get_json()["data"]
    assert data["ml_diagnostics"]["actual_flagged"] >= 1
    assert data["summary"]["by_method"].get("isoforest", 0) >= 1
    assert data["summary"]["by_method"].get("categorical", 0) >= 1
