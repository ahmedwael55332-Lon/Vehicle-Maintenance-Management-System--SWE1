"""Domain model representing a maintenance workshop or service provider."""

from dataclasses import dataclass
import sqlite3


@dataclass
class ServiceProvider:
    """Represents a row from the `service_providers` table."""

    name: str
    phone: str | None = None
    address: str | None = None
    notes: str | None = None
    provider_id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "ServiceProvider":
        """Build a ServiceProvider instance from a SQLite row."""
        return cls(
            provider_id=row["provider_id"],
            name=row["name"],
            phone=row["phone"],
            address=row["address"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
