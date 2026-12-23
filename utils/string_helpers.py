"""String processing utilities using methods, indexing, and slicing."""

import re


def clean_text(value: str | None) -> str:
    """Trim outer whitespace and collapse repeated internal spaces."""
    if value is None:
        return ""
    return " ".join(str(value).strip().split())


def normalize_optional_text(value: str | None) -> str | None:
    """Clean text and return None when empty (prevents empty-string UNIQUE collisions)."""
    cleaned = clean_text(value)
    return cleaned if cleaned else None


def normalize_plate(plate: str) -> str:
    """Standardize a license plate: trimmed, uppercase, consistent single spaces."""
    cleaned = clean_text(plate).upper()
    # Replace multiple spaces around hyphens so "abc - 123" becomes "ABC-123".
    cleaned = re.sub(r"\s*-\s*", "-", cleaned)
    return cleaned


def normalize_vin(vin: str | None) -> str | None:
    """Normalize an optional VIN (uppercase, no spaces) or return None if blank."""
    cleaned = clean_text(vin).upper().replace(" ", "")
    return cleaned if cleaned else None


def extract_plate_prefix(plate: str, length: int = 3) -> str:
    """Extract the leading segment of a normalized plate using slicing."""
    normalized = normalize_plate(plate)
    if not normalized:
        return ""
    separator_idx = normalized.find("-")
    if separator_idx > 0:
        return normalized[:separator_idx]
    return normalized[:length]


def truncate_preview(text: str | None, max_length: int = 45) -> str:
    """Shorten long notes/descriptions for table display using slicing."""
    cleaned = clean_text(text)
    if len(cleaned) <= max_length:
        return cleaned
    return f"{cleaned[: max_length - 3].rstrip()}..."


def format_currency(amount: float, symbol: str = "$") -> str:
    """Format a monetary amount with two decimal places."""
    return f"{symbol}{amount:,.2f}"
