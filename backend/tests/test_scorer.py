from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from app.engine.scorer import classify_score, score_dataframe


def test_classification_bands():
    assert classify_score(95.0) == "Excellent"
    assert classify_score(90.0) == "Excellent"
    assert classify_score(89.9) == "Good"
    assert classify_score(75.0) == "Good"
    assert classify_score(74.9) == "Needs Attention"
    assert classify_score(60.0) == "Needs Attention"
    assert classify_score(59.9) == "Poor"


def test_timeliness_unavailable_when_no_datetime_column():
    df = pd.DataFrame(
        {
            "id": [1, 2, 3, 4],
            "city": ["Pune", "Delhi", "Mumbai", "Pune"],
            "amount": [10.0, 20.0, 30.0, 40.0],
        }
    )
    result = score_dataframe(df)
    timeliness = result["dimensions"]["timeliness"]
    assert timeliness["available"] is False
    assert timeliness["score"] is None
    assert result["available_dimensions_count"] == 4
    assert result["overall_score"] == 100.0
    assert result["classification"] == "Excellent"
    assert "Accuracy is not scored" in result["config"]["accuracy_note"]


def test_scoring_detects_missing_duplicates_whitespace_casing_and_stale_dates():
    ref = datetime(2026, 12, 24, tzinfo=timezone.utc)
    df = pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 1],
            "name": ["Alice", "  Bob  ", "   ", "Carol", "Alice"],
            "city": ["Pune", "pune", "Pune", "Delhi", "Pune"],
            "amount": [10.0, np.nan, 30.0, 40.0, 10.0],
            "event_date": [
                "2026-12-20",
                "2026-12-10",
                "2025-01-01",  # stale
                "2027-06-01",  # future
                "2026-12-20",
            ],
        }
    )
    result = score_dataframe(df, max_age_days=30, reference_date=ref)
    dims = result["dimensions"]

    assert result["available_dimensions_count"] == 5
    # 1 missing out of 25 cells -> completeness = 96.0
    assert dims["completeness"]["score"] == 96.0
    # 1 duplicate row out of 5 -> uniqueness = 80.0
    assert dims["uniqueness"]["score"] == 80.0
    # Blank string in 'name' lowers validity below 100
    assert dims["validity"]["score"] < 100.0
    assert any(f["column"] == "name" for f in dims["validity"]["details"]["findings"])
    # Whitespace in 'name' + casing collision in 'city' lower consistency below 100
    assert dims["consistency"]["score"] < 100.0
    # 3 fresh (within 30d), 1 stale, 1 future -> 60.0
    assert dims["timeliness"]["available"] is True
    assert dims["timeliness"]["score"] == 60.0
    assert dims["timeliness"]["details"]["stale_count"] == 1
    assert dims["timeliness"]["details"]["future_count"] == 1


def test_custom_dimension_and_column_weights():
    df = pd.DataFrame(
        {
            "critical_col": [1.0, np.nan, 3.0, 4.0],  # 75% complete
            "optional_col": [1.0, 2.0, 3.0, 4.0],  # 100% complete
        }
    )
    res_equal = score_dataframe(df, dimension_weights={"completeness": 1, "uniqueness": 0, "validity": 0, "consistency": 0, "timeliness": 0})
    assert res_equal["overall_score"] == 87.5

    res_weighted = score_dataframe(
        df,
        dimension_weights={"completeness": 1, "uniqueness": 0, "validity": 0, "consistency": 0, "timeliness": 0},
        column_weights={"critical_col": 3.0, "optional_col": 1.0},
    )
    # (75*3 + 100*1)/4 = 81.25
    assert res_weighted["overall_score"] == 81.25


def test_zero_weight_on_all_available_dimensions_raises():
    df = pd.DataFrame({"a": [1, 2, 3]})
    with pytest.raises(ValueError):
        score_dataframe(
            df,
            dimension_weights={
                "completeness": 0,
                "uniqueness": 0,
                "validity": 0,
                "consistency": 0,
                "timeliness": 1,
            },
        )
