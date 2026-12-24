import numpy as np
import pandas as pd

from app.engine.loader import _infer_column_type
from app.utils.json_utils import to_json_safe

STATISTICAL_METHODS = ("iqr", "zscore")
MIN_SAMPLE_SIZE = 10
MAX_ANOMALIES_PER_COL_METHOD = 200


def _iqr_severity(score: float) -> str:
    if score >= 4.0:
        return "Critical"
    if score >= 2.5:
        return "High"
    if score >= 1.0:
        return "Medium"
    return "Low"


def _zscore_severity(abs_z: float) -> str:
    if abs_z >= 5.0:
        return "Critical"
    if abs_z >= 4.0:
        return "High"
    if abs_z >= 3.0:
        return "Medium"
    return "Low"


def _detect_iqr_column(
    series: pd.Series,
    column_name: str,
    multiplier: float,
    min_samples: int,
) -> tuple[list[dict], dict | None]:
    nums = pd.to_numeric(series, errors="coerce")
    finite_mask = nums.notna() & np.isfinite(nums.to_numpy(dtype=float, na_value=np.nan))
    clean = nums[finite_mask]
    n = int(len(clean))
    if n < min_samples:
        return [], {
            "column": column_name,
            "method": "iqr",
            "reason": f"Insufficient numeric values ({n} < {min_samples} required).",
        }

    q1 = float(np.percentile(clean, 25))
    q3 = float(np.percentile(clean, 75))
    iqr = q3 - q1
    if iqr == 0.0:
        return [], {
            "column": column_name,
            "method": "iqr",
            "reason": "Zero IQR (values are constant or tightly clustered around the median).",
        }

    lower = q1 - multiplier * iqr
    upper = q3 + multiplier * iqr
    outliers = clean[(clean < lower) | (clean > upper)]
    if outliers.empty:
        return [], None

    records = []
    for idx, val in outliers.items():
        v = float(val)
        direction = "above" if v > upper else "below"
        excess = (v - upper) if v > upper else (lower - v)
        score = round(excess / iqr, 4)
        severity = _iqr_severity(score)
        row_ref = int(idx) + 1
        records.append(
            to_json_safe(
                {
                    "method": "iqr",
                    "params": {"iqr_multiplier": multiplier, "min_samples": min_samples},
                    "row_ref": row_ref,
                    "column_name": column_name,
                    "detected_value": str(round(v, 6) if v != int(v) else int(v)),
                    "score": score,
                    "severity": severity,
                    "is_rule_violation": False,
                    "explanation": (
                        f"Row {row_ref}: value {round(v, 4)} in '{column_name}' is {round(score, 2)}×IQR "
                        f"{direction} the IQR fence [{round(lower, 4)}, {round(upper, 4)}] "
                        f"(Q1={round(q1, 4)}, Q3={round(q3, 4)}). "
                        f"Statistical outlier — verify before treating as a data error."
                    ),
                    "evidence": {
                        "direction": direction,
                        "q1": round(q1, 4),
                        "q3": round(q3, 4),
                        "iqr": round(iqr, 4),
                        "lower_fence": round(lower, 4),
                        "upper_fence": round(upper, 4),
                        "multiplier": multiplier,
                        "sample_size": n,
                    },
                }
            )
        )

    records.sort(key=lambda r: r["score"], reverse=True)
    return records[:MAX_ANOMALIES_PER_COL_METHOD], (
        {
            "column": column_name,
            "method": "iqr",
            "reason": f"Showing top {MAX_ANOMALIES_PER_COL_METHOD} of {len(records)} IQR outliers.",
            "truncated": True,
        }
        if len(records) > MAX_ANOMALIES_PER_COL_METHOD
        else None
    )


def _detect_zscore_column(
    series: pd.Series,
    column_name: str,
    threshold: float,
    min_samples: int,
) -> tuple[list[dict], dict | None]:
    nums = pd.to_numeric(series, errors="coerce")
    finite_mask = nums.notna() & np.isfinite(nums.to_numpy(dtype=float, na_value=np.nan))
    clean = nums[finite_mask]
    n = int(len(clean))
    if n < min_samples:
        return [], {
            "column": column_name,
            "method": "zscore",
            "reason": f"Insufficient numeric values ({n} < {min_samples} required).",
        }

    mean = float(clean.mean())
    std = float(clean.std(ddof=1))
    if std == 0.0:
        return [], {
            "column": column_name,
            "method": "zscore",
            "reason": "Constant column (standard deviation is 0).",
        }

    z_scores = (clean - mean) / std
    outliers = z_scores[z_scores.abs() > threshold]
    if outliers.empty:
        return [], None

    records = []
    for idx, z_val in outliers.items():
        v = float(clean.loc[idx])
        z = float(z_val)
        abs_z = round(abs(z), 4)
        direction = "above" if z > 0 else "below"
        severity = _zscore_severity(abs_z)
        row_ref = int(idx) + 1
        records.append(
            to_json_safe(
                {
                    "method": "zscore",
                    "params": {"z_threshold": threshold, "min_samples": min_samples},
                    "row_ref": row_ref,
                    "column_name": column_name,
                    "detected_value": str(round(v, 6) if v != int(v) else int(v)),
                    "score": abs_z,
                    "severity": severity,
                    "is_rule_violation": False,
                    "explanation": (
                        f"Row {row_ref}: value {round(v, 4)} in '{column_name}' is {round(abs_z, 2)}σ "
                        f"{direction} the mean (mean={round(mean, 4)}, std={round(std, 4)}, "
                        f"threshold={threshold}σ). "
                        f"Statistical outlier — verify before treating as a data error."
                    ),
                    "evidence": {
                        "direction": direction,
                        "z_score": round(z, 4),
                        "mean": round(mean, 4),
                        "std": round(std, 4),
                        "threshold": threshold,
                        "sample_size": n,
                    },
                }
            )
        )

    records.sort(key=lambda r: r["score"], reverse=True)
    return records[:MAX_ANOMALIES_PER_COL_METHOD], (
        {
            "column": column_name,
            "method": "zscore",
            "reason": f"Showing top {MAX_ANOMALIES_PER_COL_METHOD} of {len(records)} Z-Score outliers.",
            "truncated": True,
        }
        if len(records) > MAX_ANOMALIES_PER_COL_METHOD
        else None
    )


def detect_statistical_anomalies(
    df: pd.DataFrame,
    methods: list[str] | None = None,
    iqr_multiplier: float = 1.5,
    z_threshold: float = 3.0,
    columns: list[str] | None = None,
    min_samples: int = MIN_SAMPLE_SIZE,
) -> dict:
    """Run IQR and/or Z-Score outlier detection on numeric columns with explicit skip reasons."""
    active_methods = [m for m in (methods or list(STATISTICAL_METHODS)) if m in STATISTICAL_METHODS]
    if not active_methods:
        raise ValueError("At least one valid statistical method ('iqr' or 'zscore') is required.")

    target_cols = [str(c) for c in (columns if columns else df.columns) if c in df.columns]
    anomalies: list[dict] = []
    skipped: list[dict] = []
    evaluated_columns: list[str] = []

    for col in target_cols:
        series = df[col]
        ctype = _infer_column_type(series)
        if ctype not in ("integer", "float"):
            if columns:
                skipped.append(
                    {
                        "column": col,
                        "method": "all",
                        "reason": f"Column type '{ctype}' is not numeric.",
                    }
                )
            continue

        evaluated_columns.append(col)
        if "iqr" in active_methods:
            found, notice = _detect_iqr_column(series, col, float(iqr_multiplier), min_samples)
            anomalies.extend(found)
            if notice:
                skipped.append(notice)
        if "zscore" in active_methods:
            found, notice = _detect_zscore_column(series, col, float(z_threshold), min_samples)
            anomalies.extend(found)
            if notice:
                skipped.append(notice)

    return {
        "methods": active_methods,
        "evaluated_columns": evaluated_columns,
        "skipped": skipped,
        "anomalies": anomalies,
    }
