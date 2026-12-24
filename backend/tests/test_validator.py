import numpy as np
import pandas as pd

from app.engine.validator import evaluate_rule


def test_not_null_and_unique_rules():
    df = pd.DataFrame(
        {
            "email": ["a@x.com", "b@x.com", " ", np.nan, "a@x.com"],
            "id": [1, 2, 3, 4, 5],
        }
    )
    nn = evaluate_rule(df, "email", "not_null", {"treat_blank_as_null": True})
    assert nn["passed"] is False
    assert nn["affected_count"] == 2
    assert nn["sample_row_refs"] == [3, 4]

    uq_fail = evaluate_rule(df, "email", "unique")
    assert uq_fail["passed"] is False
    assert uq_fail["affected_count"] == 2
    assert uq_fail["sample_row_refs"] == [1, 5]

    uq_pass = evaluate_rule(df, "id", "unique")
    assert uq_pass["passed"] is True
    assert uq_pass["affected_count"] == 0


def test_min_max_range_rules():
    df = pd.DataFrame({"age": [15, 25, 45, 130, "bad"]})

    r_min = evaluate_rule(df, "age", "min", {"min_value": 18})
    assert r_min["passed"] is False
    assert r_min["affected_count"] == 2  # 15 and "bad"

    r_max = evaluate_rule(df, "age", "max", {"max_value": 100})
    assert r_max["passed"] is False
    assert r_max["affected_count"] == 2  # 130 and "bad"

    r_rng = evaluate_rule(df, "age", "range", {"min_value": 18, "max_value": 100})
    assert r_rng["passed"] is False
    assert r_rng["affected_count"] == 3


def test_regex_allowed_values_data_type_and_date_format():
    df = pd.DataFrame(
        {
            "email": ["alice@example.com", "not-an-email", "bob@test.org"],
            "status": ["open", "CLOSED", "invalid"],
            "qty": ["10", "20", "abc"],
            "dt": ["2026-01-10", "10/01/2026", "2026-03-01"],
        }
    )

    rgx = evaluate_rule(df, "email", "regex", {"pattern": r"^[^@]+@[^@]+\.[^@]+$"})
    assert rgx["passed"] is False
    assert rgx["affected_count"] == 1
    assert rgx["sample_values"] == ["not-an-email"]

    allowed_ci = evaluate_rule(
        df, "status", "allowed_values", {"values": ["open", "closed"], "case_sensitive": False}
    )
    assert allowed_ci["affected_count"] == 1
    assert allowed_ci["sample_values"] == ["invalid"]

    dtype = evaluate_rule(df, "qty", "data_type", {"expected_type": "integer"})
    assert dtype["affected_count"] == 1
    assert dtype["sample_values"] == ["abc"]

    dfmt = evaluate_rule(df, "dt", "date_format", {"format": "%Y-%m-%d"})
    assert dfmt["affected_count"] == 1
    assert dfmt["sample_values"] == ["10/01/2026"]


def test_missing_column_fails_gracefully():
    df = pd.DataFrame({"a": [1, 2, 3]})
    res = evaluate_rule(df, "missing_col", "not_null")
    assert res["passed"] is False
    assert res["missing_column"] is True
    assert res["affected_count"] == 3
