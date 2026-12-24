import numpy as np
import pandas as pd

from app.engine.loader import _infer_column_type
from app.utils.json_utils import to_json_safe

ALL_METHODS = ("iqr", "zscore", "isoforest", "categorical")
STATISTICAL_METHODS = ("iqr", "zscore")
MIN_SAMPLE_SIZE = 10
MIN_ISOFOREST_SAMPLES = 30
MIN_CATEGORICAL_SAMPLES = 20
MAX_ANOMALIES_PER_COL_METHOD = 200
MAX_ISOFOREST_ANOMALIES = 200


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


def _isoforest_severity(raw_score: float, max_score: float) -> str:
    if max_score <= 0:
        return "Low"
    ratio = raw_score / max_score
    if ratio >= 0.85:
        return "High"
    if ratio >= 0.55:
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


def _detect_isolation_forest(
    df: pd.DataFrame,
    target_cols: list[str],
    contamination: float = 0.05,
    include_categorical: bool = False,
    min_samples: int = MIN_ISOFOREST_SAMPLES,
) -> tuple[list[dict], list[dict], dict]:
    """Run multivariate Isolation Forest with explicit preprocessing and feature selection."""
    from sklearn.ensemble import IsolationForest
    from sklearn.impute import SimpleImputer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    n_rows = int(df.shape[0])
    diagnostics: dict = {
        "enabled": True,
        "sample_size": n_rows,
        "contamination": contamination,
        "numeric_features": [],
        "categorical_features": [],
        "dropped_features": [],
        "preprocessing": [],
        "expected_flagged": 0,
        "actual_flagged": 0,
    }

    if n_rows < min_samples:
        reason = f"Dataset has {n_rows} rows (minimum {min_samples} required for Isolation Forest)."
        diagnostics["skipped_reason"] = reason
        return [], [{"column": "dataset", "method": "isoforest", "reason": reason}], diagnostics

    num_cols: list[str] = []
    cat_cols: list[str] = []
    dropped: list[dict] = []

    for col in target_cols:
        series = df[col]
        ctype = _infer_column_type(series)
        missing_pct = float(series.isna().mean())
        if missing_pct > 0.5:
            dropped.append({"column": col, "reason": f"High missingness ({round(missing_pct * 100, 1)}% > 50%)."})
            continue

        if ctype in ("integer", "float"):
            nums = pd.to_numeric(series, errors="coerce")
            if nums.nunique(dropna=True) <= 1:
                dropped.append({"column": col, "reason": "Constant numeric column."})
                continue
            num_cols.append(col)
        elif include_categorical and ctype in ("string", "boolean"):
            nuniq = int(series.nunique(dropna=True))
            if 2 <= nuniq <= 15:
                cat_cols.append(col)
            else:
                dropped.append({"column": col, "reason": f"Cardinality {nuniq} outside [2, 15] for one-hot encoding."})

    diagnostics["numeric_features"] = num_cols
    diagnostics["categorical_features"] = cat_cols
    diagnostics["dropped_features"] = dropped

    if not num_cols and not cat_cols:
        reason = "No eligible non-constant features remain after preprocessing checks."
        diagnostics["skipped_reason"] = reason
        return [], [{"column": "dataset", "method": "isoforest", "reason": reason}], diagnostics

    matrices = []
    preprocessing_steps = []
    num_df_clean: pd.DataFrame | None = None

    if num_cols:
        num_raw = df[num_cols].apply(pd.to_numeric, errors="coerce")
        # Replace infinities with NaN before imputation
        num_raw = num_raw.replace([np.inf, -np.inf], np.nan)
        imputer = SimpleImputer(strategy="median")
        imputed_arr = imputer.fit_transform(num_raw)
        scaler = StandardScaler()
        scaled_arr = scaler.fit_transform(imputed_arr)
        matrices.append(scaled_arr)
        num_df_clean = pd.DataFrame(imputed_arr, columns=num_cols, index=df.index)
        preprocessing_steps.extend(["median_imputation", "standard_scaling"])

    if cat_cols:
        cat_raw = df[cat_cols].astype("object")
        cat_imputer = SimpleImputer(strategy="most_frequent")
        cat_imputed = cat_imputer.fit_transform(cat_raw)
        ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
        cat_encoded = ohe.fit_transform(cat_imputed)
        matrices.append(cat_encoded)
        preprocessing_steps.extend(["mode_imputation", "one_hot_encoding"])

    diagnostics["preprocessing"] = preprocessing_steps
    X = np.hstack(matrices)

    model = IsolationForest(
        n_estimators=150,
        contamination=contamination,
        random_state=42,
    )
    preds = model.fit_predict(X)
    raw_scores = -model.decision_function(X)  # Higher = more anomalous

    flagged_indices = np.flatnonzero(preds == -1)
    diagnostics["expected_flagged"] = int(round(n_rows * contamination))
    diagnostics["actual_flagged"] = int(len(flagged_indices))

    if len(flagged_indices) == 0:
        return [], [], diagnostics

    # Precompute robust deviation references for numeric feature attribution
    medians = num_df_clean.median() if num_df_clean is not None else None
    stds = num_df_clean.std(ddof=1).replace(0, np.nan) if num_df_clean is not None else None
    max_score = float(np.max(raw_scores[flagged_indices]))

    records = []
    for pos in flagged_indices:
        row_ref = int(pos) + 1
        anomaly_score = round(float(raw_scores[pos]), 4)
        top_features = []
        primary_col = num_cols[0] if num_cols else cat_cols[0]
        detected_repr = ""

        if num_df_clean is not None and medians is not None and stds is not None:
            row_vals = num_df_clean.iloc[int(pos)]
            z_abs = ((row_vals - medians).abs() / stds).fillna(0.0)
            top_series = z_abs.sort_values(ascending=False).head(3)
            primary_col = str(top_series.index[0])
            for feat, z_mag in top_series.items():
                val = float(row_vals[feat])
                top_features.append(
                    {
                        "feature": str(feat),
                        "value": round(val, 4),
                        "median": round(float(medians[feat]), 4),
                        "robust_deviation": round(float(z_mag), 2),
                    }
                )
            detected_repr = ", ".join(
                f"{f['feature']}={f['value']}" for f in top_features[:2]
            )
        else:
            detected_repr = ", ".join(f"{c}={df.iloc[int(pos)][c]}" for c in cat_cols[:2])

        explanation = (
            f"Row {row_ref}: flagged as a multivariate anomaly by Isolation Forest "
            f"(score={anomaly_score}, contamination={contamination}). "
            f"Top deviating feature(s): {detected_repr}. "
            f"Statistical/ML outlier — verify false-positive likelihood before acting."
        )
        records.append(
            to_json_safe(
                {
                    "method": "isoforest",
                    "params": {
                        "contamination": contamination,
                        "n_estimators": 150,
                        "include_categorical": include_categorical,
                        "features_count": len(num_cols) + len(cat_cols),
                    },
                    "row_ref": row_ref,
                    "column_name": primary_col,
                    "detected_value": detected_repr,
                    "score": anomaly_score,
                    "severity": _isoforest_severity(anomaly_score, max_score),
                    "is_rule_violation": False,
                    "explanation": explanation,
                    "evidence": {
                        "top_features": top_features,
                        "preprocessing": preprocessing_steps,
                        "total_features_used": len(num_cols) + len(cat_cols),
                    },
                }
            )
        )

    records.sort(key=lambda r: r["score"], reverse=True)
    notices = []
    if len(records) > MAX_ISOFOREST_ANOMALIES:
        notices.append(
            {
                "column": "dataset",
                "method": "isoforest",
                "reason": f"Showing top {MAX_ISOFOREST_ANOMALIES} of {len(records)} Isolation Forest detections.",
                "truncated": True,
            }
        )
    return records[:MAX_ISOFOREST_ANOMALIES], notices, diagnostics


def _detect_categorical_rare(
    df: pd.DataFrame,
    target_cols: list[str],
    rare_threshold: float = 0.02,
    min_samples: int = MIN_CATEGORICAL_SAMPLES,
) -> tuple[list[dict], list[dict]]:
    """Detect unexpectedly rare category values in low/medium-cardinality categorical columns."""
    anomalies: list[dict] = []
    skipped: list[dict] = []

    for col in target_cols:
        series = df[col]
        ctype = _infer_column_type(series)
        if ctype not in ("string", "boolean"):
            continue

        non_null = series.dropna()
        total = int(len(non_null))
        if total < min_samples:
            skipped.append(
                {
                    "column": col,
                    "method": "categorical",
                    "reason": f"Insufficient non-null values ({total} < {min_samples}).",
                }
            )
            continue

        nuniq = int(non_null.nunique())
        if nuniq < 2 or nuniq > 50 or (nuniq / total) > 0.5:
            skipped.append(
                {
                    "column": col,
                    "method": "categorical",
                    "reason": f"Skipped high-cardinality or constant column (unique={nuniq}).",
                }
            )
            continue

        vc = non_null.value_counts()
        rare_vals = []
        for cat_val, cnt in vc.items():
            freq = int(cnt) / total
            if freq < rare_threshold:
                rare_vals.append((cat_val, int(cnt), freq))

        for cat_val, cnt, freq in rare_vals[:20]:
            first_match = non_null[non_null == cat_val].index[0]
            row_ref = int(first_match) + 1
            pct = round(freq * 100.0, 2)
            rarity_score = round(1.0 / max(freq, 1e-6), 2)
            severity = "Medium" if freq < 0.005 else "Low"
            anomalies.append(
                to_json_safe(
                    {
                        "method": "categorical",
                        "params": {"rare_threshold": rare_threshold, "min_samples": min_samples},
                        "row_ref": row_ref,
                        "column_name": col,
                        "detected_value": str(cat_val),
                        "score": rarity_score,
                        "severity": severity,
                        "is_rule_violation": False,
                        "explanation": (
                            f"Category '{cat_val}' appears {cnt} time(s) ({pct}%) in '{col}' "
                            f"(first seen at row {row_ref}), below rare threshold {round(rare_threshold * 100, 1)}%."
                        ),
                        "evidence": {
                            "category": str(cat_val),
                            "count": cnt,
                            "total_non_null": total,
                            "frequency_pct": pct,
                            "rare_threshold_pct": round(rare_threshold * 100.0, 2),
                        },
                    }
                )
            )

    return anomalies, skipped


def detect_statistical_anomalies(
    df: pd.DataFrame,
    methods: list[str] | None = None,
    iqr_multiplier: float = 1.5,
    z_threshold: float = 3.0,
    contamination: float = 0.05,
    include_categorical_features: bool = False,
    rare_threshold: float = 0.02,
    columns: list[str] | None = None,
    min_samples: int = MIN_SAMPLE_SIZE,
) -> dict:
    """Run IQR, Z-Score, Isolation Forest, and/or Categorical rare-value detection."""
    active_methods = [m for m in (methods or list(STATISTICAL_METHODS)) if m in ALL_METHODS]
    if not active_methods:
        raise ValueError("At least one valid detection method is required.")

    target_cols = [str(c) for c in (columns if columns else df.columns) if c in df.columns]
    anomalies: list[dict] = []
    skipped: list[dict] = []
    evaluated_columns: list[str] = []
    ml_diagnostics: dict | None = None

    if "iqr" in active_methods or "zscore" in active_methods:
        for col in target_cols:
            series = df[col]
            ctype = _infer_column_type(series)
            if ctype not in ("integer", "float"):
                if columns:
                    skipped.append(
                        {
                            "column": col,
                            "method": "statistical",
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

    if "isoforest" in active_methods:
        ml_hits, ml_notices, ml_diagnostics = _detect_isolation_forest(
            df=df,
            target_cols=target_cols,
            contamination=float(contamination),
            include_categorical=bool(include_categorical_features),
        )
        anomalies.extend(ml_hits)
        skipped.extend(ml_notices)

    if "categorical" in active_methods:
        cat_hits, cat_notices = _detect_categorical_rare(
            df=df,
            target_cols=target_cols,
            rare_threshold=float(rare_threshold),
        )
        anomalies.extend(cat_hits)
        skipped.extend(cat_notices)

    return {
        "methods": active_methods,
        "evaluated_columns": evaluated_columns,
        "skipped": skipped,
        "anomalies": anomalies,
        "ml_diagnostics": ml_diagnostics,
    }
