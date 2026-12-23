"""ISO-8601 date and timestamp utilities (YYYY-MM-DD / YYYY-MM-DD HH:MM:SS)."""

from datetime import date, datetime, timedelta

DATE_FORMAT = "%Y-%m-%d"
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def current_date_str() -> str:
    """Return today's date as an ISO-8601 string."""
    return date.today().strftime(DATE_FORMAT)


def current_timestamp_str() -> str:
    """Return the current local timestamp as an ISO-8601 string."""
    return datetime.now().strftime(TIMESTAMP_FORMAT)


def parse_iso_date(value: str) -> date:
    """Parse a strict YYYY-MM-DD string into a calendar date object."""
    text = str(value).strip()
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        raise ValueError(f"Date '{value}' must follow the YYYY-MM-DD format.")
    # Raises ValueError for impossible calendar dates (e.g., 2026-02-30).
    return date.fromisoformat(text)


def extract_year_month(iso_date: str) -> str:
    """Return the 'YYYY-MM' period slice from an ISO-8601 date string."""
    parse_iso_date(iso_date)
    return iso_date.strip()[:7]


def days_until(iso_date: str, reference: date | None = None) -> int:
    """Return signed number of days from reference date (today) until iso_date."""
    target = parse_iso_date(iso_date)
    today = reference if reference is not None else date.today()
    return (target - today).days


def add_days(iso_date: str, days: int) -> str:
    """Return a new ISO-8601 date string shifted forward by the given number of days."""
    base = parse_iso_date(iso_date)
    return (base + timedelta(days=days)).strftime(DATE_FORMAT)
