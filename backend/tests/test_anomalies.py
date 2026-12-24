import pandas as pd

from app.engine.anomalies import detect_statistical_anomalies


def test_iqr_and_zscore_detect_known_outliers():
    # 19 normal values around 100 + 1 extreme outlier (5000)
    values = [98, 99, 100, 101, 102, 99, 100, 101, 98, 102, 100, 99, 101, 100, 99, 102, 98, 101, 100, 5000]
    df = pd.DataFrame({"revenue": values, "label": ["ok"] * 20})

    result = detect_statistical_anomalies(
        df, methods=["iqr", "zscore"], iqr_multiplier=1.5, z_threshold=3.0
    )
    assert result["evaluated_columns"] == ["revenue"]
    iqr_hits = [a for a in result["anomalies"] if a["method"] == "iqr"]
    z_hits = [a for a in result["anomalies"] if a["method"] == "zscore"]

    assert len(iqr_hits) == 1
    assert iqr_hits[0]["row_ref"] == 20
    assert iqr_hits[0]["is_rule_violation"] is False
    assert "IQR" in iqr_hits[0]["explanation"]

    assert len(z_hits) == 1
    assert z_hits[0]["row_ref"] == 20
    assert z_hits[0]["score"] > 3.0
    assert z_hits[0]["severity"] in ("High", "Critical")
    assert "Statistical outlier" in z_hits[0]["explanation"]


def test_constant_and_small_columns_are_skipped_honestly():
    df_const = pd.DataFrame({"flat": [42.0] * 15})
    res_const = detect_statistical_anomalies(df_const, methods=["iqr", "zscore"])
    assert res_const["anomalies"] == []
    assert len(res_const["skipped"]) == 2
    assert any("Zero IQR" in s["reason"] for s in res_const["skipped"])
    assert any("Constant" in s["reason"] for s in res_const["skipped"])

    df_small = pd.DataFrame({"tiny": [1, 2, 3, 100]})
    res_small = detect_statistical_anomalies(df_small, methods=["iqr", "zscore"])
    assert res_small["anomalies"] == []
    assert all("Insufficient" in s["reason"] for s in res_small["skipped"])
