"""Domain model representing an upcoming or recurring maintenance schedule."""

from dataclasses import dataclass
import sqlite3


@dataclass
class MaintenanceSchedule:
    """Represents a row from the `maintenance_schedules` table plus joined display fields."""

    vehicle_id: int
    category_id: int
    title: str
    provider_id: int | None = None
    due_date: str | None = None
    due_odometer: int | None = None
    recurrence_interval_days: int | None = None
    recurrence_interval_km: int | None = None
    schedule_status: str = "Pending"
    notes: str | None = None
    schedule_id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    # Optional fields populated by joined queries / business-logic evaluation
    plate_number: str | None = None
    vehicle_label: str | None = None
    vehicle_odometer: int | None = None
    category_name: str | None = None
    provider_name: str | None = None
    urgency_status: str | None = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "MaintenanceSchedule":
        """Build a MaintenanceSchedule instance from a SQLite row (supports optional JOIN columns)."""
        keys = set(row.keys())
        vehicle_label = None
        if {"plate_number", "make", "model"}.issubset(keys):
            vehicle_label = f"{row['plate_number']} - {row['make']} {row['model']}"

        return cls(
            schedule_id=row["schedule_id"],
            vehicle_id=row["vehicle_id"],
            category_id=row["category_id"],
            provider_id=row["provider_id"],
            title=row["title"],
            due_date=row["due_date"],
            due_odometer=row["due_odometer"],
            recurrence_interval_days=row["recurrence_interval_days"],
            recurrence_interval_km=row["recurrence_interval_km"],
            schedule_status=row["schedule_status"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            plate_number=row["plate_number"] if "plate_number" in keys else None,
            vehicle_label=vehicle_label,
            vehicle_odometer=row["current_odometer"] if "current_odometer" in keys else None,
            category_name=row["category_name"] if "category_name" in keys else None,
            provider_name=row["provider_name"] if "provider_name" in keys else None,
        )
