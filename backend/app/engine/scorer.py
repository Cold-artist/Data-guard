from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from app.engine.loader import _infer_column_type
from app.utils.json_utils import to_json_safe

DIMENSIONS = (
    "completeness",
    "uniqueness",
    "validity",
    "consistency",
    "timeliness",
)

DEFAULT_DIMENSION_WEIGHTS = {dim: 1.0 for dim in DIMENSIONS}


def classify_score(score: float) -> str:
    if score >= 90.0:
        return "Excellent"
    if score >= 75.0:
        return "Good"
    if score >= 60.0:
        return "Needs Attention"
    return "Poor"


def _weighted_average(pairs: list[tuple[float, float]]) -> float | None:
    valid = [(val, w) for val, w in pairs if w > 0]
    if not valid:
        return None
    total_w = sum(w for _, w in valid)
    if total_w <= 0:
        return None
    return round(sum(val * w for val, w in valid) / total_w, 2)


def _col_weight(column_weights: dict[str, float], col_name: str) -> float:
    w = column_weights.get(col_name, 1.0)
    try:
        wf = float(w)
    except (TypeError, ValueError):
        return 1.0
    return wf if wf > 0 else 0.0


def _score_completeness(df: pd.DataFrame, col_weights: dict[str, float]) -> dict:
    row_count = int(df.shape[0])
    if row_count == 0 or df.shape[1] == 0:
        return {
            "available": False,
            "score": None,
            "reason": "Dataset has no rows or columns.",
            "details": {},
        }

    weighted_pairs: list[tuple[float, float]] = []
    column_breakdown = []
    for col in df.columns:
        missing = int(df[col].isna().sum())
        pct = round(((row_count - missing) / row_count) * 100.0, 2)
        w = _col_weight(col_weights, str(col))
        weighted_pairs.append((pct, w))
        column_breakdown.append(
            {
                "column": str(col),
                "completeness_pct": pct,
                "missing_count": missing,
                "weight": w,
            }
        )

    score = _weighted_average(weighted_pairs)
    if score is None:
        return {
            "available": False,
            "score": None,
            "reason": "All column importance weights are zero.",
            "details": {},
        }

    worst = sorted(column_breakdown, key=lambda c: c["completeness_pct"])[:5]
    return {
        "available": True,
        "score": score,
        "reason": "Importance-weighted percentage of non-null values across columns.",
        "details": {
            "total_missing_cells": int(df.isna().sum().sum()),
            "total_cells": int(row_count * df.shape[1]),
            "lowest_columns": worst,
        },
    }


def _score_uniqueness(df: pd.DataFrame) -> dict:
    row_count = int(df.shape[0])
    if row_count == 0:
        return {
            "available": False,
            "score": None,
            "reason": "Dataset has no rows.",
            "details": {},
        }

    try:
        duplicate_rows = int(df.duplicated().sum())
    except TypeError:
        duplicate_rows = int(df.astype(str).duplicated().sum())

    score = round(((row_count - duplicate_rows) / row_count) * 100.0, 2)
    return {
        "available": True,
        "score": score,
        "reason": "Percentage of non-duplicate records across the dataset.",
        "details": {
            "row_count": row_count,
            "duplicate_row_count": duplicate_rows,
            "duplicate_row_pct": round((duplicate_rows / row_count) * 100.0, 2),
        },
    }


def _score_validity(
    df: pd.DataFrame,
    inferred_types: dict[str, str],
    col_weights: dict[str, float],
) -> dict:
    weighted_pairs: list[tuple[float, float]] = []
    findings = []

    for col in df.columns:
        col_name = str(col)
        series = df[col]
        non_null = series.dropna()
        if non_null.empty:
            continue

        ctype = inferred_types[col_name]
        invalid_count = 0
        check_type = None

        if ctype in ("integer", "float"):
            check_type = "finite_numeric"
            nums = pd.to_numeric(non_null, errors="coerce")
            invalid_count = int((nums.isna() | ~np.isfinite(nums.to_numpy(dtype=float))).sum())
        elif ctype == "datetime":
            check_type = "parseable_datetime"
            parsed = pd.to_datetime(non_null, errors="coerce", format="mixed")
            invalid_count = int(parsed.isna().sum())
        elif ctype == "string":
            check_type = "non_blank_string"
            str_vals = non_null.astype(str)
            invalid_count = int((str_vals.str.strip() == "").sum())
        else:
            continue

        total = int(len(non_null))
        valid_pct = round(((total - invalid_count) / total) * 100.0, 2)
        w = _col_weight(col_weights, col_name)
        weighted_pairs.append((valid_pct, w))

        if invalid_count > 0:
            findings.append(
                {
                    "column": col_name,
                    "check": check_type,
                    "invalid_count": invalid_count,
                    "total_checked": total,
                    "valid_pct": valid_pct,
                }
            )

    score = _weighted_average(weighted_pairs)
    if score is None:
        return {
            "available": False,
            "score": None,
            "reason": "No non-null columns eligible for baseline structural validity checks.",
            "details": {},
        }

    return {
        "available": True,
        "score": score,
        "reason": (
            "Baseline structural validity (finite numerics, parseable dates, non-blank strings). "
            "Custom rule validation is added in Phase 5."
        ),
        "details": {
            "columns_checked": len(weighted_pairs),
            "findings": findings,
        },
    }


def _score_consistency(
    df: pd.DataFrame,
    inferred_types: dict[str, str],
    col_weights: dict[str, float],
) -> dict:
    weighted_pairs: list[tuple[float, float]] = []
    findings = []

    for col in df.columns:
        col_name = str(col)
        ctype = inferred_types[col_name]
        if ctype != "string":
            continue

        non_null = df[col].dropna()
        if non_null.empty:
            continue

        total = int(len(non_null))
        issues_for_col = []
        inconsistent_mask = pd.Series(False, index=non_null.index)

        # 1. Mixed raw Python types inside an object column (e.g. numbers mixed with strings)
        if pd.api.types.is_object_dtype(non_null):
            raw_types = non_null.map(lambda v: type(v).__name__)
            if raw_types.nunique() > 1:
                dominant = raw_types.value_counts().idxmax()
                mixed_mask = raw_types != dominant
                mixed_count = int(mixed_mask.sum())
                if mixed_count > 0:
                    inconsistent_mask = inconsistent_mask | mixed_mask
                    issues_for_col.append(
                        {
                            "type": "mixed_types",
                            "count": mixed_count,
                            "detail": f"Dominant type '{dominant}', found {raw_types.nunique()} types.",
                        }
                    )

        str_series = non_null.astype(str)

        # 2. Leading/trailing whitespace inconsistency
        ws_mask = str_series != str_series.str.strip()
        ws_count = int(ws_mask.sum())
        if ws_count > 0:
            inconsistent_mask = inconsistent_mask | ws_mask
            issues_for_col.append(
                {
                    "type": "leading_trailing_whitespace",
                    "count": ws_count,
                    "detail": f"{ws_count} value(s) contain extra leading or trailing whitespace.",
                }
            )

        # 3. Casing inconsistency for categorical-like strings
        normalized = str_series.str.strip().str.lower()
        n_unique_norm = int(normalized.nunique())
        if n_unique_norm > 0 and n_unique_norm <= max(50, int(total * 0.5)):
            variant_map = (
                pd.DataFrame({"norm": normalized, "raw": str_series.str.strip()})
                .groupby("norm")["raw"]
                .nunique()
            )
            colliding_norms = set(variant_map[variant_map > 1].index)
            if colliding_norms:
                case_mask = normalized.isin(colliding_norms)
                case_count = int(case_mask.sum())
                # Penalize only minority casing variants so we measure actual deviations
                dominant_forms = (
                    pd.DataFrame({"norm": normalized, "raw": str_series.str.strip()})
                    .groupby("norm")["raw"]
                    .agg(lambda s: s.value_counts().idxmax())
                    .to_dict()
                )
                deviation_mask = case_mask & (
                    str_series.str.strip() != normalized.map(dominant_forms)
                )
                inconsistent_mask = inconsistent_mask | deviation_mask
                sample_groups = [
                    sorted(
                        str_series[normalized == key].str.strip().unique().tolist()
                    )[:4]
                    for key in sorted(colliding_norms)[:3]
                ]
                issues_for_col.append(
                    {
                        "type": "casing_inconsistency",
                        "count": int(deviation_mask.sum()),
                        "total_affected": case_count,
                        "examples": sample_groups,
                    }
                )

        bad_count = int(inconsistent_mask.sum())
        consistency_pct = round(((total - bad_count) / total) * 100.0, 2)
        w = _col_weight(col_weights, col_name)
        weighted_pairs.append((consistency_pct, w))

        if issues_for_col:
            findings.append(
                {
                    "column": col_name,
                    "consistency_pct": consistency_pct,
                    "issues": issues_for_col,
                }
            )

    score = _weighted_average(weighted_pairs)
    if score is None:
        return {
            "available": False,
            "score": None,
            "reason": "No string/categorical columns present for consistency checks.",
            "details": {},
        }

    return {
        "available": True,
        "score": score,
        "reason": "Measures mixed types, extra whitespace, and casing inconsistencies across string columns.",
        "details": {
            "columns_checked": len(weighted_pairs),
            "findings": findings,
        },
    }


def _score_timeliness(
    df: pd.DataFrame,
    inferred_types: dict[str, str],
    max_age_days: int = 90,
    timeliness_column: str | None = None,
    reference_date: datetime | None = None,
) -> dict:
    dt_columns = [c for c, t in inferred_types.items() if t == "datetime"]
    if not dt_columns:
        return {
            "available": False,
            "score": None,
            "reason": "No datetime column detected in dataset. Timeliness is excluded from the overall score.",
            "details": {"datetime_columns": []},
        }

    selected_col = timeliness_column if timeliness_column in dt_columns else dt_columns[0]
    parsed = pd.to_datetime(df[selected_col], errors="coerce", format="mixed", utc=True).dropna()
    if parsed.empty:
        return {
            "available": False,
            "score": None,
            "reason": f"Selected datetime column '{selected_col}' has no parseable timestamps.",
            "details": {"datetime_columns": dt_columns, "column": selected_col},
        }

    ref = reference_date or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)

    cutoff_old = ref - timedelta(days=int(max_age_days))
    cutoff_future = ref + timedelta(days=1)

    stale_count = int((parsed < cutoff_old).sum())
    future_count = int((parsed > cutoff_future).sum())
    total = int(len(parsed))
    fresh_count = total - stale_count - future_count
    score = round((fresh_count / total) * 100.0, 2)

    return {
        "available": True,
        "score": score,
        "reason": (
            f"Percentage of timestamps in '{selected_col}' within the last {int(max_age_days)} days "
            f"(not stale or future-dated relative to reference date)."
        ),
        "details": {
            "column": selected_col,
            "datetime_columns": dt_columns,
            "reference_date": ref.date().isoformat(),
            "max_age_days": int(max_age_days),
            "earliest": parsed.min().isoformat(),
            "latest": parsed.max().isoformat(),
            "total_timestamps": total,
            "fresh_count": fresh_count,
            "stale_count": stale_count,
            "future_count": future_count,
        },
    }


def score_dataframe(
    df: pd.DataFrame,
    dimension_weights: dict[str, float] | None = None,
    column_weights: dict[str, float] | None = None,
    max_age_days: int = 90,
    timeliness_column: str | None = None,
    reference_date: datetime | None = None,
) -> dict:
    """Evaluate data quality across the 5 PRD dimensions without fabricating unavailable scores."""
    weights = {**DEFAULT_DIMENSION_WEIGHTS}
    if dimension_weights:
        for dim in DIMENSIONS:
            if dim in dimension_weights and dimension_weights[dim] is not None:
                weights[dim] = max(0.0, float(dimension_weights[dim]))

    col_w = {str(k): max(0.0, float(v)) for k, v in (column_weights or {}).items()}
    inferred_types = {str(col): _infer_column_type(df[col]) for col in df.columns}

    dimensions = {
        "completeness": _score_completeness(df, col_w),
        "uniqueness": _score_uniqueness(df),
        "validity": _score_validity(df, inferred_types, col_w),
        "consistency": _score_consistency(df, inferred_types, col_w),
        "timeliness": _score_timeliness(
            df,
            inferred_types,
            max_age_days=max_age_days,
            timeliness_column=timeliness_column,
            reference_date=reference_date,
        ),
    }

    available_pairs = [
        (float(info["score"]), weights[dim])
        for dim, info in dimensions.items()
        if info["available"] and info["score"] is not None and weights[dim] > 0
    ]

    if not available_pairs:
        # Fallback: if user zeroed out only the available dimensions, raise clearly in service layer
        raise ValueError("No available quality dimensions have a positive weight.")

    overall_score = _weighted_average(available_pairs)
    assert overall_score is not None

    return to_json_safe(
        {
            "overall_score": overall_score,
            "classification": classify_score(overall_score),
            "available_dimensions_count": sum(
                1 for info in dimensions.values() if info["available"]
            ),
            "dimensions": dimensions,
            "weights": weights,
            "config": {
                "max_age_days": int(max_age_days),
                "timeliness_column": timeliness_column,
                "accuracy_note": (
                    "Accuracy is not scored because no trusted external reference dataset is provided."
                ),
            },
        }
    )
