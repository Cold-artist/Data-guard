from pathlib import Path

import pandas as pd

from app.utils.json_utils import to_json_safe

ALLOWED_EXTENSIONS = {"csv", "xlsx", "json"}


class DatasetLoadError(Exception):
    """Raised when an uploaded dataset file cannot be parsed or fails basic validation."""


def normalize_extension(filename: str) -> str:
    if not filename or "." not in filename:
        raise DatasetLoadError("File must have a valid extension (.csv, .xlsx, or .json).")
    ext = filename.rsplit(".", 1)[1].strip().lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DatasetLoadError(
            f"Unsupported file format '.{ext}'. Allowed formats: CSV, XLSX, JSON."
        )
    return ext


def _infer_column_type(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_integer_dtype(series):
        return "integer"
    if pd.api.types.is_float_dtype(series):
        return "float"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
        non_null = series.dropna()
        if len(non_null) == 0:
            return "string"
        sample = non_null.head(50).astype(str)
        parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
        if parsed.notna().mean() >= 0.8 and not sample.str.fullmatch(r"\d+").all():
            return "datetime"
    return "string"


def load_dataframe(file_path: str | Path, file_format: str) -> pd.DataFrame:
    path = Path(file_path)
    fmt = file_format.lower().lstrip(".")
    if not path.is_file():
        raise DatasetLoadError("Dataset file could not be found.")
    if path.stat().st_size == 0:
        raise DatasetLoadError("Uploaded file is empty.")

    try:
        if fmt == "csv":
            last_error: Exception | None = None
            df: pd.DataFrame | None = None
            for encoding in ("utf-8-sig", "utf-8", "latin-1"):
                try:
                    df = pd.read_csv(path, encoding=encoding)
                    break
                except UnicodeDecodeError as exc:
                    last_error = exc
            if df is None:
                raise DatasetLoadError(f"Unable to decode CSV file encoding: {last_error}")
        elif fmt == "xlsx":
            df = pd.read_excel(path, engine="openpyxl")
        elif fmt == "json":
            try:
                df = pd.read_json(path)
            except ValueError:
                df = pd.read_json(path, lines=True)
        else:
            raise DatasetLoadError(f"Unsupported file format '{fmt}'.")
    except DatasetLoadError:
        raise
    except pd.errors.EmptyDataError as exc:
        raise DatasetLoadError("Uploaded file contains no data.") from exc
    except Exception as exc:
        raise DatasetLoadError(f"Could not parse {fmt.upper()} file: {exc}") from exc

    if df.shape[1] == 0:
        raise DatasetLoadError("Dataset contains no columns.")
    if df.shape[0] == 0:
        raise DatasetLoadError("Dataset contains no rows.")

    # Normalize column names cleanly to strings
    df.columns = [str(col).strip() if str(col).strip() else f"column_{i}" for i, col in enumerate(df.columns)]
    return df


def extract_schema_summary(df: pd.DataFrame) -> list[dict]:
    columns = []
    for col in df.columns:
        columns.append(
            {
                "name": str(col),
                "inferred_type": _infer_column_type(df[col]),
            }
        )
    return columns


def build_preview(df: pd.DataFrame, page: int = 1, per_page: int = 25) -> dict:
    total_rows = int(df.shape[0])
    start = max(0, (page - 1) * per_page)
    end = start + per_page
    window = df.iloc[start:end]

    rows = []
    for idx, record in enumerate(window.to_dict(orient="records"), start=start + 1):
        rows.append(
            {
                "_row_number": idx,
                **{str(k): to_json_safe(v) for k, v in record.items()},
            }
        )

    total_pages = (total_rows + per_page - 1) // per_page if per_page > 0 else 0
    return {
        "columns": [str(col) for col in df.columns],
        "rows": rows,
        "page": page,
        "per_page": per_page,
        "total_rows": total_rows,
        "total_pages": total_pages,
    }
