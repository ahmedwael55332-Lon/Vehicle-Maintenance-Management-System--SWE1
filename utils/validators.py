"""Centralized input and domain validation functions.

Every validator raises ValidationError with a clear, user-friendly message
explaining what went wrong and how to correct it.
"""

from datetime import date
import math

from utils.date_helpers import parse_iso_date
from utils.exceptions import ValidationError
from utils.string_helpers import (
    clean_text,
    normalize_optional_text,
    normalize_plate,
    normalize_vin,
)

# Immutable tuples of allowed values matching SQLite CHECK constraints.
FUEL_TYPES: tuple[str, ...] = ("Gasoline", "Diesel", "Hybrid", "Electric", "Other")
VEHICLE_STATUSES: tuple[str, ...] = ("Active", "Inactive", "Sold")
SCHEDULE_STATUSES: tuple[str, ...] = ("Pending", "Completed", "Cancelled")

# Sets derived from tuples for fast membership checks.
FUEL_TYPE_SET: set[str] = set(FUEL_TYPES)
VEHICLE_STATUS_SET: set[str] = set(VEHICLE_STATUSES)
SCHEDULE_STATUS_SET: set[str] = set(SCHEDULE_STATUSES)


def validate_required_text(value: str | None, field_name: str, max_length: int = 200) -> str:
    """Ensure a text field is non-blank and within max_length."""
    cleaned = clean_text(value)
    if not cleaned:
        raise ValidationError(f"{field_name} is required and cannot be blank.")
    if len(cleaned) > max_length:
        raise ValidationError(f"{field_name} must be {max_length} characters or fewer.")
    return cleaned


def validate_plate_number(value: str | None) -> str:
    """Normalize and validate a vehicle license plate."""
    plate = normalize_plate(value or "")
    if not plate:
        raise ValidationError("Plate number is required.")
    if len(plate) < 2 or len(plate) > 20:
        raise ValidationError("Plate number must be between 2 and 20 characters.")
    if not any(ch.isalnum() for ch in plate):
        raise ValidationError("Plate number must contain at least one letter or digit.")
    return plate


def validate_vin(value: str | None) -> str | None:
    """Validate optional VIN (returns None when blank)."""
    vin = normalize_vin(value)
    if vin is None:
        return None
    if len(vin) < 5 or len(vin) > 20:
        raise ValidationError("VIN must be between 5 and 20 characters when provided.")
    if not vin.isalnum():
        raise ValidationError("VIN may contain only letters and numbers.")
    return vin


def validate_year(value: int | str) -> int:
    """Validate vehicle model year between 1900 and next calendar year."""
    try:
        year = int(str(value).strip())
    except (ValueError, TypeError) as exc:
        raise ValidationError("Year must be a valid whole number (e.g., 2022).") from exc

    max_year = date.today().year + 1
    if year < 1900 or year > max_year:
        raise ValidationError(f"Year must be between 1900 and {max_year}.")
    return year


def validate_choice(value: str | None, allowed: set[str] | tuple[str, ...], field_name: str) -> str:
    """Ensure a value matches one of the permitted choices."""
    cleaned = clean_text(value)
    if cleaned not in allowed:
        options_text = ", ".join(sorted(allowed))
        raise ValidationError(f"{field_name} must be one of: {options_text}.")
    return cleaned


def validate_non_negative_int(value: int | str | None, field_name: str) -> int:
    """Parse and validate a non-negative integer (e.g., odometer reading)."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a valid whole number.")
    if value is None or str(value).strip() == "":
        raise ValidationError(f"{field_name} is required.")
    raw = str(value).strip().replace(",", "")
    try:
        number = int(raw)
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a valid whole number.") from exc

    if number < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    return number


def validate_optional_non_negative_int(value: int | str | None, field_name: str) -> int | None:
    """Parse an optional non-negative integer; return None if blank."""
    if value is None or str(value).strip() == "":
        return None
    return validate_non_negative_int(value, field_name)


def validate_optional_positive_int(value: int | str | None, field_name: str) -> int | None:
    """Parse an optional strictly positive integer (e.g., recurrence interval)."""
    parsed = validate_optional_non_negative_int(value, field_name)
    if parsed is not None and parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return parsed


def validate_cost(value: float | int | str | None, field_name: str = "Cost") -> float:
    """Parse a non-negative finite monetary cost rounded to 2 decimal places."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a valid number (e.g., 75.50).")
    if value is None or str(value).strip() == "":
        raise ValidationError(f"{field_name} is required.")
    raw = str(value).strip().replace(",", "")
    try:
        amount = float(raw)
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a valid number (e.g., 75.50).") from exc

    if not math.isfinite(amount):
        raise ValidationError(f"{field_name} must be a finite valid number.")
    if amount < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    return round(amount, 2)


def validate_iso_date(
    value: str | None,
    field_name: str,
    allow_future: bool = True,
) -> str:
    """Validate a strict calendar date in YYYY-MM-DD format."""
    cleaned = clean_text(value)
    if not cleaned:
        raise ValidationError(f"{field_name} is required (YYYY-MM-DD).")
    try:
        parsed = parse_iso_date(cleaned)
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a valid calendar date (YYYY-MM-DD).") from exc

    if not allow_future and parsed > date.today():
        raise ValidationError(f"{field_name} cannot be in the future.")
    return cleaned


def validate_optional_iso_date(value: str | None, field_name: str) -> str | None:
    """Validate an optional YYYY-MM-DD date; return None if blank."""
    cleaned = normalize_optional_text(value)
    if cleaned is None:
        return None
    return validate_iso_date(cleaned, field_name, allow_future=True)


def validate_date_range(start_date: str | None, end_date: str | None) -> tuple[str | None, str | None]:
    """Validate optional start/end dates and return them as an immutable tuple."""
    start = validate_optional_iso_date(start_date, "Start date")
    end = validate_optional_iso_date(end_date, "End date")
    if start is not None and end is not None and parse_iso_date(start) > parse_iso_date(end):
        raise ValidationError("Start date cannot be later than end date.")
    return (start, end)


def validate_positive_id(value: int | str | None, field_name: str) -> int:
    """Ensure a database primary/foreign key ID is a positive integer."""
    parsed = validate_non_negative_int(value, field_name)
    if parsed <= 0:
        raise ValidationError(f"{field_name} must be a valid positive identifier.")
    return parsed


def validate_optional_id(value: int | str | None, field_name: str) -> int | None:
    """Validate an optional foreign-key ID; return None if blank."""
    if value is None or str(value).strip() == "":
        return None
    return validate_positive_id(value, field_name)
