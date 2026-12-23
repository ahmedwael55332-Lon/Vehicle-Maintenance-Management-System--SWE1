"""Domain model representing a completed maintenance record and its cost."""

from dataclasses import dataclass
import sqlite3


@dataclass
class MaintenanceRecord:
    """Represents a row from the `maintenance_records` table plus joined display fields."""

    vehicle_id: int
    category_id: int
    service_date: str
    odometer_at_service: int
    cost: float
    description: str
    provider_id: int | None = None
    schedule_id: int | None = None
    invoice_ref: str | None = None
    notes: str | None = None
    record_id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    # Optional fields populated by joined queries
    plate_number: str | None = None
    vehicle_label: str | None = None
    category_name: str | None = None
    provider_name: str | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "MaintenanceRecord":
        """Build a MaintenanceRecord instance from a SQLite row (supports optional JOIN columns)."""
        keys = set(row.keys())
        vehicle_label = None
        if {"plate_number", "make", "model"}.issubset(keys):
            vehicle_label = f"{row['plate_number']} - {row['make']} {row['model']}"

        return cls(
            record_id=row["record_id"],
            vehicle_id=row["vehicle_id"],
            category_id=row["category_id"],
            provider_id=row["provider_id"],
            schedule_id=row["schedule_id"],
            service_date=row["service_date"],
            odometer_at_service=row["odometer_at_service"],
            cost=round(float(row["cost"]), 2),
            description=row["description"],
            invoice_ref=row["invoice_ref"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            plate_number=row["plate_number"] if "plate_number" in keys else None,
            vehicle_label=vehicle_label,
            category_name=row["category_name"] if "category_name" in keys else None,
            provider_name=row["provider_name"] if "provider_name" in keys else None,
        )
