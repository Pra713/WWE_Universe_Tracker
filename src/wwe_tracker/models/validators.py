"""Shared Pydantic field coercion helpers for tabular CSV/Excel/Sheet inputs."""

import math
from numbers import Real
from typing import Any


def _is_missing(value: Any) -> bool:
    """Return True if value is None, NaN, NaT/NA, or a blank string."""
    if value is None:
        return True
    if isinstance(value, bool):
        return False
    if isinstance(value, Real) and math.isnan(float(value)):
        return True
    if type(value).__name__ in ("NAType", "NaTType"):
        return True
    return isinstance(value, str) and value.strip() == ""


def clean_optional_str(value: Any) -> str:
    """Coerce None/NaN/blank to empty string, otherwise strip whitespace."""
    if _is_missing(value):
        return ""
    return str(value).strip()


def clean_required_str(value: Any, *, field_name: str) -> str:
    """Coerce a required string field, raising ValueError if blank or missing."""
    cleaned = clean_optional_str(value)
    if not cleaned:
        raise ValueError(f"{field_name} cannot be blank")
    return cleaned


def clean_optional_int(value: Any) -> int | None:
    """Coerce None/NaN/blank to None, otherwise parse integer (handles float strings like '5.0')."""
    if _is_missing(value):
        return None
    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid integer value")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return int(float(str(value).strip()))


def clean_int(value: Any, *, default: int = 0) -> int:
    """Coerce value to int, returning default when blank or missing."""
    parsed = clean_optional_int(value)
    return default if parsed is None else parsed


def clean_float(value: Any, *, default: float = 0.0) -> float:
    """Coerce value to float, returning default when blank or missing."""
    if _is_missing(value):
        return default
    return float(str(value).strip())
