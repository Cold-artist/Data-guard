import math
from datetime import date, datetime
from decimal import Decimal
from typing import Any


def to_json_safe(value: Any) -> Any:
    """Convert pandas/numpy/datetime/non-finite floats into strict JSON-safe values."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, str)):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    if isinstance(value, Decimal):
        if not value.is_finite():
            return None
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()

    # Handle pandas NA / NaT and numpy scalar types without importing pandas globally
    type_name = type(value).__name__
    module_name = type(value).__module__
    if type_name in ("NAType", "NaTType"):
        return None
    if hasattr(value, "item") and module_name.startswith("numpy"):
        return to_json_safe(value.item())
    if hasattr(value, "isoformat") and callable(value.isoformat):
        try:
            iso = value.isoformat()
            return None if iso == "NaT" else iso
        except Exception:
            pass
    if isinstance(value, dict):
        return {str(k): to_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_json_safe(v) for v in value]
    return str(value)
