"""Domain model representing a maintenance service category."""

from dataclasses import dataclass
import sqlite3


@dataclass
class ServiceCategory:
    """Represents a row from the `service_categories` table."""

    name: str
    description: str | None = None
    is_default: bool = False
    category_id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "ServiceCategory":
        """Build a ServiceCategory instance from a SQLite row."""
        return cls(
            category_id=row["category_id"],
            name=row["name"],
            description=row["description"],
            is_default=bool(row["is_default"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
