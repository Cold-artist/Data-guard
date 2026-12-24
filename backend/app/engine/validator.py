import re
from datetime import datetime

import numpy as np
import pandas as pd

from app.utils.json_utils import to_json_safe

RULE_TYPES = (
    "not_null",
    "unique",
    "min",
    "max",
    "range",
    "regex",
    "allowed_values",
    "data_type",
    "date_format",
)

SEVERITIES = ("Critical", "High", "Medium", "Low")
EXPECTED_DATA_TYPES = ("integer", "float", "numeric", "boolean", "datetime", "string")


def _sample_failures(series: pd.Series, fail_mask: pd.Series, limit: int = 10) -> tuple[list, list[int]]:
    failed_idx = np.flatnonzero(fail_mask.to_numpy(dtype=bool))
    sample_rows = [int(i + 1) for i in failed_idx[:limit]]
    sample_vals = [to_json_safe(series.iloc[int(i)]) for i in failed_idx[:limit]]
    return sample_vals, sample_rows


def _build_result(
    rule_type: str,
    column_name: str,
    checked_count: int,
    fail_mask: pd.Series,
    series: pd.Series,
    message: str,
) -> dict:
    affected_count = int(fail_mask.sum())
    sample_values, sample_row_refs = _sample_failures(series, fail_mask)
    failure_pct = round((affected_count / checked_count) * 100.0, 2) if checked_count > 0 else 0.0
    return {
        "passed": affected_count == 0,
        "rule_type": rule_type,
        "column_name": column_name,
        "checked_count": int(checked_count),
        "affected_count": affected_count,
        "failure_pct": failure_pct,
        "sample_values": sample_values,
        "sample_row_refs": sample_row_refs,
        "message": message if affected_count > 0 else f"All {checked_count} checked value(s) satisfied '{rule_type}'.",
    }


def _check_type_series(non_null: pd.Series, expected_type: str) -> pd.Series:
    """Return boolean fail mask (True = does NOT match expected_type)."""
    if expected_type == "integer":
        def _is_int(v) -> bool:
            if isinstance(v, bool):
                return False
            if isinstance(v, (int, np.integer)):
                return True
            if isinstance(v, (float, np.floating)):
                return np.isfinite(v) and float(v).is_integer()
            try:
                f = float(str(v).strip())
                return np.isfinite(f) and f.is_integer()
            except (TypeError, ValueError):
                return False

        return ~non_null.map(_is_int)

    if expected_type in ("float", "numeric"):
        nums = pd.to_numeric(non_null, errors="coerce")
        is_bool = non_null.map(lambda v: isinstance(v, bool))
        return nums.isna() | ~np.isfinite(nums.to_numpy(dtype=float)) | is_bool

    if expected_type == "boolean":
        valid_tokens = {"true", "false", "1", "0", "yes", "no"}
        def _is_bool(v) -> bool:
            if isinstance(v, (bool, np.bool_)):
                return True
            if isinstance(v, (int, np.integer)) and int(v) in (0, 1):
                return True
            return isinstance(v, str) and v.strip().lower() in valid_tokens

        return ~non_null.map(_is_bool)

    if expected_type == "datetime":
        parsed = pd.to_datetime(non_null, errors="coerce", format="mixed")
        return parsed.isna()

    if expected_type == "string":
        return ~non_null.map(lambda v: isinstance(v, str))

    return pd.Series(False, index=non_null.index)


def evaluate_rule(
    df: pd.DataFrame,
    column_name: str,
    rule_type: str,
    config: dict | None = None,
) -> dict:
    """Evaluate a single column-level validation rule against a DataFrame."""
    cfg = config or {}
    if column_name not in df.columns:
        return {
            "passed": False,
            "rule_type": rule_type,
            "column_name": column_name,
            "checked_count": 0,
            "affected_count": int(df.shape[0]),
            "failure_pct": 100.0 if df.shape[0] > 0 else 0.0,
            "sample_values": [],
            "sample_row_refs": [],
            "message": f"Column '{column_name}' does not exist in dataset.",
            "missing_column": True,
        }

    series = df[column_name]
    total_rows = int(len(series))

    if rule_type == "not_null":
        fail_mask = series.isna()
        if cfg.get("treat_blank_as_null", True):
            blank_mask = series.notna() & series.astype(str).str.strip().eq("")
            fail_mask = fail_mask | blank_mask
        return _build_result(
            rule_type,
            column_name,
            total_rows,
            fail_mask,
            series,
            f"Found {int(fail_mask.sum())} null/blank value(s) in '{column_name}'.",
        )

    if rule_type == "unique":
        non_null_mask = series.notna()
        dup_mask = non_null_mask & series.duplicated(keep=False)
        checked = int(non_null_mask.sum())
        return _build_result(
            rule_type,
            column_name,
            checked,
            dup_mask,
            series,
            f"Found {int(dup_mask.sum())} row(s) with duplicate values in '{column_name}'.",
        )

    non_null_mask = series.notna()
    non_null = series[non_null_mask]
    checked = int(len(non_null))
    full_fail = pd.Series(False, index=series.index)

    if checked == 0:
        return _build_result(rule_type, column_name, 0, full_fail, series, "")

    if rule_type in ("min", "max", "range"):
        nums = pd.to_numeric(non_null, errors="coerce")
        sub_fail = nums.isna() | ~np.isfinite(nums.to_numpy(dtype=float))
        desc = []
        if rule_type in ("min", "range"):
            min_v = float(cfg["min_value"])
            sub_fail = sub_fail | (nums < min_v)
            desc.append(f">= {min_v}")
        if rule_type in ("max", "range"):
            max_v = float(cfg["max_value"])
            sub_fail = sub_fail | (nums > max_v)
            desc.append(f"<= {max_v}")
        full_fail.loc[non_null.index] = sub_fail
        return _build_result(
            rule_type,
            column_name,
            checked,
            full_fail,
            series,
            f"Found {int(full_fail.sum())} value(s) in '{column_name}' failing numeric constraint ({' and '.join(desc)}).",
        )

    if rule_type == "regex":
        pattern = str(cfg["pattern"])
        flags = 0 if cfg.get("case_sensitive", True) else re.IGNORECASE
        compiled = re.compile(pattern, flags)
        sub_fail = ~non_null.astype(str).map(lambda s: bool(compiled.search(s)))
        full_fail.loc[non_null.index] = sub_fail
        return _build_result(
            rule_type,
            column_name,
            checked,
            full_fail,
            series,
            f"Found {int(full_fail.sum())} value(s) in '{column_name}' not matching pattern '{pattern}'.",
        )

    if rule_type == "allowed_values":
        allowed = cfg.get("values", [])
        case_sensitive = bool(cfg.get("case_sensitive", True))
        if case_sensitive:
            allowed_set = {str(v) for v in allowed}
            sub_fail = ~non_null.astype(str).isin(allowed_set)
        else:
            allowed_set = {str(v).strip().lower() for v in allowed}
            sub_fail = ~non_null.astype(str).str.strip().str.lower().isin(allowed_set)
        full_fail.loc[non_null.index] = sub_fail
        return _build_result(
            rule_type,
            column_name,
            checked,
            full_fail,
            series,
            f"Found {int(full_fail.sum())} value(s) in '{column_name}' outside allowed set.",
        )

    if rule_type == "data_type":
        expected = str(cfg["expected_type"]).lower()
        sub_fail = _check_type_series(non_null, expected)
        full_fail.loc[non_null.index] = sub_fail
        return _build_result(
            rule_type,
            column_name,
            checked,
            full_fail,
            series,
            f"Found {int(full_fail.sum())} value(s) in '{column_name}' not conforming to type '{expected}'.",
        )

    if rule_type == "date_format":
        date_fmt = str(cfg["format"])
        def _matches_fmt(v) -> bool:
            try:
                datetime.strptime(str(v).strip(), date_fmt)
                return True
            except (TypeError, ValueError):
                return False

        sub_fail = ~non_null.map(_matches_fmt)
        full_fail.loc[non_null.index] = sub_fail
        return _build_result(
            rule_type,
            column_name,
            checked,
            full_fail,
            series,
            f"Found {int(full_fail.sum())} value(s) in '{column_name}' not matching date format '{date_fmt}'.",
        )

    raise ValueError(f"Unsupported rule type: {rule_type}")
