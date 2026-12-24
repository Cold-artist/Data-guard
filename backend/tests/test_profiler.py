import numpy as np
import pandas as pd

from app.engine.profiler import profile_dataframe


def test_profile_mixed_types_and_duplicates():
    df = pd.DataFrame(
        {
            "amount": [10.0, 20.0, 30.0, 40.0, np.nan, -5.0, 0.0, 20.0],
            "category": ["A", "B", "A", "A", "C", "B", "A", "B"],
            "created_at": [
                "2026-01-01",
                "2026-01-05",
                "2026-02-01",
                "2026-02-10",
                "2026-03-01",
                "2026-03-15",
                "2026-04-01",
                "2026-01-05",
            ],
            "flag": [True, False, True, True, False, True, False, False],
        }
    )
    # Add an exact duplicate row
    df = pd.concat([df, df.iloc[[1]]], ignore_index=True)

    result = profile_dataframe(df)
    ov = result["overview"]
    assert ov["row_count"] == 9
    assert ov["col_count"] == 4
    # Row 7 already matched row 1, plus the appended copy of row 1 = 2 duplicates
    assert ov["duplicate_row_count"] == 2
    assert ov["missing_cell_count"] == 1
    assert ov["memory_bytes"] > 0
    assert ov["type_breakdown"]["float"] == 1
    assert ov["type_breakdown"]["string"] == 1
    assert ov["type_breakdown"]["datetime"] == 1
    assert ov["type_breakdown"]["boolean"] == 1

    cols = {c["name"]: c for c in result["columns"]}

    amount = cols["amount"]
    assert amount["missing_count"] == 1
    assert amount["non_null_count"] == 8
    assert amount["stats"]["min"] == -5.0
    assert amount["stats"]["max"] == 40.0
    assert amount["stats"]["zeros_count"] == 1
    assert amount["stats"]["negatives_count"] == 1
    assert len(amount["stats"]["histogram"]) >= 2

    cat = cols["category"]
    assert cat["unique_count"] == 3
    assert cat["stats"]["top_values"][0]["value"] == "A"
    assert cat["stats"]["avg_length"] == 1.0

    dt = cols["created_at"]
    assert dt["stats"]["earliest"].startswith("2026-01-01")
    assert dt["stats"]["latest"].startswith("2026-04-01")
    assert len(dt["stats"]["distribution"]) >= 1


def test_profile_handles_constant_and_all_null_columns():
    df = pd.DataFrame(
        {
            "const_num": [5.0, 5.0, 5.0, 5.0],
            "empty_col": [np.nan, np.nan, np.nan, np.nan],
        }
    )
    result = profile_dataframe(df)
    cols = {c["name"]: c for c in result["columns"]}

    assert cols["const_num"]["stats"]["constant"] is True
    assert cols["const_num"]["stats"]["std"] == 0.0
    assert cols["const_num"]["stats"]["skewness"] is None
    assert len(cols["const_num"]["stats"]["histogram"]) == 1

    assert cols["empty_col"]["missing_pct"] == 100.0
    assert cols["empty_col"]["completeness_pct"] == 0.0
    assert cols["empty_col"]["stats"]["all_null"] is True
