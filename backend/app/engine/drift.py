import numpy as np
import pandas as pd
from scipy.spatial.distance import jensenshannon
from scipy.stats import chi2_contingency, ks_2samp

from app.engine.loader import _infer_column_type
from app.engine.schema_diff import diff_schemas, extract_schema_snapshot
from app.utils.json_utils import to_json_safe

EPS = 1e-6
MIN_DRIFT_SAMPLES = 10


def _compute_psi(ref_probs: np.ndarray, curr_probs: np.ndarray) -> float:
    p = np.clip(ref_probs.astype(float), EPS, None)
    q = np.clip(curr_probs.astype(float), EPS, None)
    p = p / p.sum()
    q = q / q.sum()
    return float(np.sum((q - p) * np.log(q / p)))


def _compute_js_divergence(ref_probs: np.ndarray, curr_probs: np.ndarray) -> float:
    p = np.clip(ref_probs.astype(float), EPS, None)
    q = np.clip(curr_probs.astype(float), EPS, None)
    p = p / p.sum()
    q = q / q.sum()
    dist = float(jensenshannon(p, q, base=2.0))
    if not np.isfinite(dist):
        return 0.0
    return float(dist ** 2)


def _classify_drift(psi: float, js_div: float, p_value: float | None) -> str:
    if psi >= 0.2 or js_div >= 0.2:
        return "Significant Drift"
    if psi >= 0.1 or js_div >= 0.1 or (p_value is not None and p_value < 0.05 and psi >= 0.05):
        return "Moderate Drift"
    return "No Drift"


def _format_edge(val: float) -> str:
    if abs(val) >= 1000 or (val != 0 and abs(val) < 0.01):
        return f"{val:.2g}"
    if val == int(val):
        return str(int(val))
    return f"{val:.2f}"


def _drift_numeric(col_name: str, ref_s: pd.Series, curr_s: pd.Series) -> dict:
    r = pd.to_numeric(ref_s, errors="coerce")
    c = pd.to_numeric(curr_s, errors="coerce")
    r_clean = r[r.notna() & np.isfinite(r.to_numpy(dtype=float, na_value=np.nan))].to_numpy(dtype=float)
    c_clean = c[c.notna() & np.isfinite(c.to_numpy(dtype=float, na_value=np.nan))].to_numpy(dtype=float)

    if len(r_clean) < MIN_DRIFT_SAMPLES or len(c_clean) < MIN_DRIFT_SAMPLES:
        return {
            "column": col_name,
            "data_type": "numeric",
            "status": "Skipped",
            "psi": None,
            "js_divergence": None,
            "ks_stat": None,
            "chi2_stat": None,
            "p_value": None,
            "distribution": [],
            "explanation": (
                f"Insufficient finite numeric values (reference={len(r_clean)}, "
                f"current={len(c_clean)}, minimum={MIN_DRIFT_SAMPLES})."
            ),
        }

    # Quantile-based bins from reference, covering combined range
    quantiles = np.linspace(0, 1, 9)
    edges = np.unique(np.quantile(r_clean, quantiles))
    if len(edges) < 2:
        # Constant reference column: check if current shifted away
        all_min = float(min(r_clean.min(), c_clean.min()))
        all_max = float(max(r_clean.max(), c_clean.max()))
        if all_min == all_max:
            return {
                "column": col_name,
                "data_type": "numeric",
                "status": "No Drift",
                "psi": 0.0,
                "js_divergence": 0.0,
                "ks_stat": 0.0,
                "chi2_stat": None,
                "p_value": 1.0,
                "distribution": [],
                "explanation": f"Both reference and current values are constant at {round(all_min, 4)}.",
            }
        edges = np.linspace(all_min, all_max, 5)
    else:
        edges[0] = min(float(edges[0]), float(c_clean.min()))
        edges[-1] = max(float(edges[-1]), float(c_clean.max()))

    ref_counts, _ = np.histogram(r_clean, bins=edges)
    curr_counts, _ = np.histogram(c_clean, bins=edges)
    ref_probs = ref_counts / max(1, ref_counts.sum())
    curr_probs = curr_counts / max(1, curr_counts.sum())

    psi = round(_compute_psi(ref_probs, curr_probs), 4)
    js_div = round(_compute_js_divergence(ref_probs, curr_probs), 4)
    ks_res = ks_2samp(r_clean, c_clean)
    ks_stat = round(float(ks_res.statistic), 4)
    p_val = round(float(ks_res.pvalue), 6)
    status = _classify_drift(psi, js_div, p_val)

    distribution = [
        {
            "label": f"{_format_edge(float(edges[i]))}–{_format_edge(float(edges[i + 1]))}",
            "reference_pct": round(float(ref_probs[i]) * 100.0, 2),
            "current_pct": round(float(curr_probs[i]) * 100.0, 2),
        }
        for i in range(len(ref_counts))
    ]

    ref_mean = round(float(np.mean(r_clean)), 4)
    curr_mean = round(float(np.mean(c_clean)), 4)
    explanation = (
        f"{status}: PSI={psi}, KS={ks_stat} (p={p_val}), JS={js_div}. "
        f"Mean shifted from {ref_mean} to {curr_mean}."
    )

    return to_json_safe(
        {
            "column": col_name,
            "data_type": "numeric",
            "status": status,
            "psi": psi,
            "js_divergence": js_div,
            "ks_stat": ks_stat,
            "chi2_stat": None,
            "p_value": p_val,
            "reference_mean": ref_mean,
            "current_mean": curr_mean,
            "distribution": distribution,
            "explanation": explanation,
        }
    )


def _drift_categorical(col_name: str, ref_s: pd.Series, curr_s: pd.Series) -> dict:
    r_clean = ref_s.dropna().astype(str)
    c_clean = curr_s.dropna().astype(str)

    if len(r_clean) < MIN_DRIFT_SAMPLES or len(c_clean) < MIN_DRIFT_SAMPLES:
        return {
            "column": col_name,
            "data_type": "categorical",
            "status": "Skipped",
            "psi": None,
            "js_divergence": None,
            "ks_stat": None,
            "chi2_stat": None,
            "p_value": None,
            "distribution": [],
            "explanation": (
                f"Insufficient non-null values (reference={len(r_clean)}, "
                f"current={len(c_clean)}, minimum={MIN_DRIFT_SAMPLES})."
            ),
        }

    combined = pd.concat([r_clean, c_clean], ignore_index=True)
    nuniq = int(combined.nunique())
    if nuniq > 50 and (nuniq / len(combined)) > 0.8:
        return {
            "column": col_name,
            "data_type": "categorical",
            "status": "Skipped",
            "psi": None,
            "js_divergence": None,
            "ks_stat": None,
            "chi2_stat": None,
            "p_value": None,
            "distribution": [],
            "explanation": f"High-cardinality column ({nuniq} unique values); skipped category drift.",
        }

    top_cats = combined.value_counts().head(10).index.tolist()
    ref_mapped = r_clean.where(r_clean.isin(top_cats), other="Other")
    curr_mapped = c_clean.where(c_clean.isin(top_cats), other="Other")

    labels = list(top_cats)
    if (ref_mapped == "Other").any() or (curr_mapped == "Other").any():
        labels.append("Other")

    r_vc = ref_mapped.value_counts()
    c_vc = curr_mapped.value_counts()
    ref_counts = np.array([int(r_vc.get(lbl, 0)) for lbl in labels], dtype=float)
    curr_counts = np.array([int(c_vc.get(lbl, 0)) for lbl in labels], dtype=float)

    ref_probs = ref_counts / max(1.0, ref_counts.sum())
    curr_probs = curr_counts / max(1.0, curr_counts.sum())

    psi = round(_compute_psi(ref_probs, curr_probs), 4)
    js_div = round(_compute_js_divergence(ref_probs, curr_probs), 4)

    chi2_stat = None
    p_val = None
    if len(labels) >= 2:
        table = np.vstack([ref_counts, curr_counts])
        try:
            chi2_val, pv, _, _ = chi2_contingency(table)
            chi2_stat = round(float(chi2_val), 4)
            p_val = round(float(pv), 6)
        except ValueError:
            chi2_stat = None
            p_val = None

    status = _classify_drift(psi, js_div, p_val)
    distribution = [
        {
            "label": str(labels[i]),
            "reference_pct": round(float(ref_probs[i]) * 100.0, 2),
            "current_pct": round(float(curr_probs[i]) * 100.0, 2),
        }
        for i in range(len(labels))
    ]
    explanation = (
        f"{status}: PSI={psi}, JS={js_div}"
        + (f", Chi²={chi2_stat} (p={p_val})." if chi2_stat is not None else ".")
    )

    return to_json_safe(
        {
            "column": col_name,
            "data_type": "categorical",
            "status": status,
            "psi": psi,
            "js_divergence": js_div,
            "ks_stat": None,
            "chi2_stat": chi2_stat,
            "p_value": p_val,
            "distribution": distribution,
            "explanation": explanation,
        }
    )


def compare_dataframes(
    ref_df: pd.DataFrame,
    curr_df: pd.DataFrame,
    nullability_shift_threshold: float = 10.0,
) -> dict:
    """Compare schema and feature distributions between reference and current DataFrames."""
    ref_schema = extract_schema_snapshot(ref_df)
    curr_schema = extract_schema_snapshot(curr_df)
    schema_diff = diff_schemas(
        ref_schema,
        curr_schema,
        nullability_shift_threshold=nullability_shift_threshold,
    )

    ref_types = {c["name"]: c["inferred_type"] for c in ref_schema}
    curr_types = {c["name"]: c["inferred_type"] for c in curr_schema}
    shared_cols = sorted(set(ref_types.keys()) & set(curr_types.keys()))

    results = []
    evaluated_count = 0
    drifted_count = 0
    has_significant = False
    has_moderate = False

    for col in shared_cols:
        r_type = ref_types[col]
        c_type = curr_types[col]

        r_num = r_type in ("integer", "float")
        c_num = c_type in ("integer", "float")
        if r_num != c_num or (not r_num and r_type == "datetime" and c_type != "datetime") or (not c_num and c_type == "datetime" and r_type != "datetime"):
            results.append(
                {
                    "column": col,
                    "data_type": f"{r_type} → {c_type}",
                    "status": "Type Mismatch",
                    "psi": None,
                    "js_divergence": None,
                    "ks_stat": None,
                    "chi2_stat": None,
                    "p_value": None,
                    "distribution": [],
                    "explanation": f"Column type changed from '{r_type}' to '{c_type}'. Distribution test skipped.",
                }
            )
            continue

        if r_type == "datetime" and c_type == "datetime":
            results.append(
                {
                    "column": col,
                    "data_type": "datetime",
                    "status": "Skipped",
                    "psi": None,
                    "js_divergence": None,
                    "ks_stat": None,
                    "chi2_stat": None,
                    "p_value": None,
                    "distribution": [],
                    "explanation": "Datetime columns are tracked via Timeliness and schema checks.",
                }
            )
            continue

        if r_num and c_num:
            col_res = _drift_numeric(col, ref_df[col], curr_df[col])
        else:
            col_res = _drift_categorical(col, ref_df[col], curr_df[col])

        results.append(col_res)
        if col_res["status"] not in ("Skipped", "Type Mismatch"):
            evaluated_count += 1
            if col_res["status"] == "Significant Drift":
                drifted_count += 1
                has_significant = True
            elif col_res["status"] == "Moderate Drift":
                drifted_count += 1
                has_moderate = True

    if has_significant:
        overall_status = "Significant Drift"
    elif has_moderate:
        overall_status = "Moderate Drift"
    else:
        overall_status = "No Drift"

    return {
        "overall_status": overall_status,
        "evaluated_columns_count": evaluated_count,
        "drifted_columns_count": drifted_count,
        "schema_diff": schema_diff,
        "reference_schema": ref_schema,
        "current_schema": curr_schema,
        "columns": results,
    }
