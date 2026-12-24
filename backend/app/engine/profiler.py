import numpy as np
import pandas as pd

from app.engine.loader import _infer_column_type
from app.utils.json_utils import to_json_safe


def _round_pct(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return round((numerator / denominator) * 100.0, 2)


def _format_bin_edge(val: float) -> str:
    if abs(val) >= 1000 or (val != 0 and abs(val) < 0.01):
        return f"{val:.2g}"
    if val == int(val):
        return str(int(val))
    return f"{val:.2f}"


def _profile_numeric(series: pd.Series) -> dict:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if clean.empty:
        return {"all_null": True, "constant": False, "histogram": []}

    values = clean.to_numpy(dtype=float)
    min_val = float(np.min(values))
    max_val = float(np.max(values))
    q25 = float(np.percentile(values, 25))
    median = float(np.percentile(values, 50))
    q75 = float(np.percentile(values, 75))
    is_constant = min_val == max_val

    std_val = float(clean.std(ddof=1)) if len(clean) > 1 else 0.0
    skew_val = float(clean.skew()) if len(clean) > 2 and not is_constant else None

    histogram = []
    if is_constant:
        histogram.append(
            {
                "label": _format_bin_edge(min_val),
                "start": to_json_safe(min_val),
                "end": to_json_safe(max_val),
                "count": int(len(values)),
            }
        )
    else:
        num_bins = min(10, max(2, int(np.sqrt(len(values)))))
        counts, edges = np.histogram(values, bins=num_bins)
        for i, count in enumerate(counts):
            start = float(edges[i])
            end = float(edges[i + 1])
            histogram.append(
                {
                    "label": f"{_format_bin_edge(start)}–{_format_bin_edge(end)}",
                    "start": to_json_safe(round(start, 4)),
                    "end": to_json_safe(round(end, 4)),
                    "count": int(count),
                }
            )

    return to_json_safe(
        {
            "all_null": False,
            "constant": is_constant,
            "mean": round(float(np.mean(values)), 4),
            "median": round(median, 4),
            "std": round(std_val, 4),
            "min": round(min_val, 4),
            "max": round(max_val, 4),
            "q25": round(q25, 4),
            "q75": round(q75, 4),
            "iqr": round(q75 - q25, 4),
            "zeros_count": int(np.sum(values == 0)),
            "negatives_count": int(np.sum(values < 0)),
            "skewness": round(skew_val, 4) if skew_val is not None else None,
            "histogram": histogram,
        }
    )


def _profile_categorical(series: pd.Series, inferred_type: str) -> dict:
    clean = series.dropna()
    total_non_null = int(len(clean))
    if total_non_null == 0:
        return {"all_null": True, "is_constant": False, "top_values": []}

    vc = clean.value_counts()
    top_values = []
    for val, cnt in vc.head(10).items():
        top_values.append(
            {
                "value": str(to_json_safe(val)),
                "count": int(cnt),
                "pct": _round_pct(int(cnt), total_non_null),
            }
        )

    unique_count = int(clean.nunique())
    result = {
        "all_null": False,
        "is_constant": unique_count == 1,
        "is_high_cardinality": total_non_null >= 20 and (unique_count / total_non_null) > 0.8,
        "top_values": top_values,
        "other_count": int(max(0, total_non_null - vc.head(10).sum())),
    }

    if inferred_type == "string":
        lengths = clean.astype(str).str.len()
        result["avg_length"] = round(float(lengths.mean()), 2)
        result["min_length"] = int(lengths.min())
        result["max_length"] = int(lengths.max())
        result["empty_string_count"] = int((clean.astype(str).str.strip() == "").sum())

    return to_json_safe(result)


def _profile_datetime(series: pd.Series) -> dict:
    parsed = pd.to_datetime(series, errors="coerce", format="mixed")
    valid = parsed.dropna()
    invalid_coerced = int(series.notna().sum() - valid.shape[0])

    if valid.empty:
        return {
            "all_null": True,
            "invalid_parse_count": invalid_coerced,
            "distribution": [],
        }

    earliest = valid.min()
    latest = valid.max()
    span_days = int((latest - earliest).days)

    # Choose bucket granularity based on date span
    if span_days > 365 * 2:
        freq = "YE"
        fmt = "%Y"
    elif span_days > 60:
        freq = "ME"
        fmt = "%Y-%m"
    else:
        freq = "D"
        fmt = "%Y-%m-%d"

    counts = valid.dt.to_period("Y" if freq == "YE" else "M" if freq == "ME" else "D").value_counts().sort_index()
    if len(counts) > 12:
        # Downsample evenly into up to 12 buckets if dense
        step = max(1, len(counts) // 12)
        counts = counts.iloc[::step].head(12)

    distribution = [
        {"label": period.strftime(fmt), "count": int(cnt)}
        for period, cnt in counts.items()
    ]

    return to_json_safe(
        {
            "all_null": False,
            "earliest": earliest.isoformat(),
            "latest": latest.isoformat(),
            "date_range_days": span_days,
            "invalid_parse_count": invalid_coerced,
            "distribution": distribution,
        }
    )


def profile_dataframe(df: pd.DataFrame) -> dict:
    """Compute dataset-level overview and column-level profile statistics."""
    row_count = int(df.shape[0])
    col_count = int(df.shape[1])
    total_cells = row_count * col_count
    memory_bytes = int(df.memory_usage(deep=True).sum())

    # Safely compute duplicate rows even when DataFrame contains unhashable JSON objects
    try:
        duplicate_row_count = int(df.duplicated().sum())
    except TypeError:
        duplicate_row_count = int(df.astype(str).duplicated().sum())

    missing_cell_count = int(df.isna().sum().sum())
    type_breakdown: dict[str, int] = {}
    columns_profile: list[dict] = []

    for position, col in enumerate(df.columns):
        series = df[col]
        inferred_type = _infer_column_type(series)
        type_breakdown[inferred_type] = type_breakdown.get(inferred_type, 0) + 1

        missing_count = int(series.isna().sum())
        non_null_count = int(row_count - missing_count)
        try:
            unique_count = int(series.dropna().nunique())
        except TypeError:
            unique_count = int(series.dropna().astype(str).nunique())

        cardinality_ratio = round(unique_count / non_null_count, 4) if non_null_count > 0 else 0.0
        completeness_pct = _round_pct(non_null_count, row_count)
        missing_pct = _round_pct(missing_count, row_count)
        uniqueness_pct = _round_pct(unique_count, non_null_count)

        sample_values = [
            to_json_safe(v) for v in series.dropna().drop_duplicates().head(5).tolist()
        ]

        if inferred_type in ("integer", "float"):
            stats = _profile_numeric(series)
        elif inferred_type == "datetime":
            stats = _profile_datetime(series)
        else:
            stats = _profile_categorical(series, inferred_type)

        stats["sample_values"] = sample_values

        columns_profile.append(
            {
                "name": str(col),
                "position": position,
                "inferred_type": inferred_type,
                "non_null_count": non_null_count,
                "missing_count": missing_count,
                "missing_pct": missing_pct,
                "unique_count": unique_count,
                "cardinality_ratio": cardinality_ratio,
                "completeness_pct": completeness_pct,
                "uniqueness_pct": uniqueness_pct,
                "stats": stats,
            }
        )

    return {
        "overview": {
            "row_count": row_count,
            "col_count": col_count,
            "memory_bytes": memory_bytes,
            "duplicate_row_count": duplicate_row_count,
            "duplicate_row_pct": _round_pct(duplicate_row_count, row_count),
            "total_cells": total_cells,
            "missing_cell_count": missing_cell_count,
            "missing_cell_pct": _round_pct(missing_cell_count, total_cells),
            "type_breakdown": type_breakdown,
        },
        "columns": columns_profile,
    }
