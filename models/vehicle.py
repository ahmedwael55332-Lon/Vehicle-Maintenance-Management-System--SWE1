"""Domain model representing a vehicle profile."""

from dataclasses import dataclass
import sqlite3

from utils.string_helpers import extract_plate_prefix


@dataclass
class Vehicle:
    """Represents a row from the `vehicles` table."""

    plate_number: str
    make: str
    model: str
    year: int
    fuel_type: str
    current_odometer: int = 0
    status: str = "Active"
    vin: str | None = None
    notes: str | None = None
    vehicle_id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    @property
    def display_name(self) -> str:
        """Human-friendly label used in dropdowns, histories, and reports."""
        return f"{self.plate_number} - {self.year} {self.make} {self.model}"

    @property
    def plate_prefix(self) -> str:
        """Leading region/fleet code extracted from the plate via slicing."""
        return extract_plate_prefix(self.plate_number)

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Vehicle":
        """Build a Vehicle instance from a SQLite row."""
        return cls(
            vehicle_id=row["vehicle_id"],
            plate_number=row["plate_number"],
            make=row["make"],
            model=row["model"],
            year=row["year"],
            fuel_type=row["fuel_type"],
            vin=row["vin"],
            current_odometer=row["current_odometer"],
            status=row["status"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
