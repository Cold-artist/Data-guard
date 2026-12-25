import pandas as pd

from app.engine.loader import _infer_column_type


def extract_schema_snapshot(df: pd.DataFrame) -> list[dict]:
    """Capture column names, inferred types, and nullability statistics."""
    row_count = int(df.shape[0])
    cols = []
    for col in df.columns:
        series = df[col]
        missing = int(series.isna().sum())
        nullable_pct = round((missing / row_count) * 100.0, 2) if row_count > 0 else 0.0
        cols.append(
            {
                "name": str(col),
                "inferred_type": _infer_column_type(series),
                "missing_count": missing,
                "nullable_pct": nullable_pct,
                "row_count": row_count,
            }
        )
    return cols


def diff_schemas(
    reference_schema: list[dict],
    current_schema: list[dict],
    nullability_shift_threshold: float = 10.0,
) -> dict:
    """Compare reference and current schema snapshots."""
    ref_map = {c["name"]: c for c in reference_schema}
    curr_map = {c["name"]: c for c in current_schema}

    ref_names = set(ref_map.keys())
    curr_names = set(curr_map.keys())

    added_columns = [
        {"name": name, "inferred_type": curr_map[name]["inferred_type"]}
        for name in sorted(curr_names - ref_names)
    ]
    removed_columns = [
        {"name": name, "inferred_type": ref_map[name]["inferred_type"]}
        for name in sorted(ref_names - curr_names)
    ]

    type_changes = []
    nullability_shifts = []
    for name in sorted(ref_names & curr_names):
        ref_c = ref_map[name]
        curr_c = curr_map[name]
        if ref_c["inferred_type"] != curr_c["inferred_type"]:
            type_changes.append(
                {
                    "column": name,
                    "from_type": ref_c["inferred_type"],
                    "to_type": curr_c["inferred_type"],
                }
            )
        delta_pct = round(curr_c.get("nullable_pct", 0.0) - ref_c.get("nullable_pct", 0.0), 2)
        if abs(delta_pct) >= nullability_shift_threshold:
            nullability_shifts.append(
                {
                    "column": name,
                    "from_pct": ref_c.get("nullable_pct", 0.0),
                    "to_pct": curr_c.get("nullable_pct", 0.0),
                    "delta_pct": delta_pct,
                }
            )

    has_changes = bool(added_columns or removed_columns or type_changes or nullability_shifts)
    has_breaking = bool(removed_columns or type_changes)

    parts = []
    if added_columns:
        parts.append(f"{len(added_columns)} added")
    if removed_columns:
        parts.append(f"{len(removed_columns)} removed")
    if type_changes:
        parts.append(f"{len(type_changes)} type change(s)")
    if nullability_shifts:
        parts.append(f"{len(nullability_shifts)} nullability shift(s)")
    summary = ", ".join(parts) if parts else "Schemas match with no significant nullability shifts."

    return {
        "has_changes": has_changes,
        "has_breaking_changes": has_breaking,
        "added_columns": added_columns,
        "removed_columns": removed_columns,
        "type_changes": type_changes,
        "nullability_shifts": nullability_shifts,
        "nullability_shift_threshold": float(nullability_shift_threshold),
        "summary": summary,
    }
