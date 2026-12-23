"""SQLite repository for Maintenance Scheduling CRUD and filtering operations."""

import sqlite3

from database.connection import DatabaseManager
from models.schedule import MaintenanceSchedule
from utils.date_helpers import current_timestamp_str
from utils.exceptions import (
    ConstraintError,
    DatabaseError,
    NotFoundError,
    ValidationError,
)
from utils.string_helpers import normalize_optional_text
from utils.validators import (
    SCHEDULE_STATUS_SET,
    validate_choice,
    validate_optional_id,
    validate_optional_iso_date,
    validate_optional_non_negative_int,
    validate_optional_positive_int,
    validate_positive_id,
    validate_required_text,
)

BASE_JOIN_SELECT = """
    SELECT
        s.*,
        v.plate_number,
        v.make,
        v.model,
        v.current_odometer,
        c.name AS category_name,
        p.name AS provider_name
    FROM maintenance_schedules s
    INNER JOIN vehicles v ON s.vehicle_id = v.vehicle_id
    INNER JOIN service_categories c ON s.category_id = c.category_id
    LEFT JOIN service_providers p ON s.provider_id = p.provider_id
"""


class ScheduleRepository:
    """Handles all parameterized SQLite operations on `maintenance_schedules`."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def _validate_schedule_fields(self, schedule: MaintenanceSchedule) -> tuple:
        """Validate schedule inputs and enforce at least one due trigger."""
        vehicle_id = validate_positive_id(schedule.vehicle_id, "Vehicle")
        category_id = validate_positive_id(schedule.category_id, "Service category")
        provider_id = validate_optional_id(schedule.provider_id, "Service provider")
        title = validate_required_text(schedule.title, "Schedule title", 120)
        due_date = validate_optional_iso_date(schedule.due_date, "Due date")
        due_odometer = validate_optional_non_negative_int(schedule.due_odometer, "Due odometer")
        interval_days = validate_optional_positive_int(
            schedule.recurrence_interval_days, "Recurrence interval (days)"
        )
        interval_km = validate_optional_positive_int(
            schedule.recurrence_interval_km, "Recurrence interval (km)"
        )
        status = validate_choice(schedule.schedule_status, SCHEDULE_STATUS_SET, "Schedule status")
        notes = normalize_optional_text(schedule.notes)

        if due_date is None and due_odometer is None:
            raise ValidationError("Provide at least a due date or a due odometer reading.")

        return (
            vehicle_id,
            category_id,
            provider_id,
            title,
            due_date,
            due_odometer,
            interval_days,
            interval_km,
            status,
            notes,
        )

    def create(
        self,
        schedule: MaintenanceSchedule,
        conn: sqlite3.Connection | None = None,
    ) -> MaintenanceSchedule:
        """Insert a new upcoming maintenance schedule."""
        values = self._validate_schedule_fields(schedule)
        now = current_timestamp_str()

        def _insert(active_conn: sqlite3.Connection) -> int:
            cursor = active_conn.execute(
                """
                INSERT INTO maintenance_schedules (
                    vehicle_id, category_id, provider_id, title,
                    due_date, due_odometer, recurrence_interval_days,
                    recurrence_interval_km, schedule_status, notes,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (*values, now, now),
            )
            return int(cursor.lastrowid)

        try:
            if conn is not None:
                schedule_id = _insert(conn)
                row = conn.execute(
                    BASE_JOIN_SELECT + " WHERE s.schedule_id = ?",
                    (schedule_id,),
                ).fetchone()
                return MaintenanceSchedule.from_row(row)

            with self.db_manager.transaction() as tx_conn:
                schedule_id = _insert(tx_conn)
        except sqlite3.IntegrityError as exc:
            if "foreign key" in str(exc).lower():
                raise ConstraintError(
                    "Selected vehicle, category, or service provider does not exist."
                ) from exc
            raise ValidationError(f"Invalid schedule data: {exc}") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to create maintenance schedule: {exc}") from exc

        return self.get_by_id(schedule_id)

    def get_by_id(self, schedule_id: int) -> MaintenanceSchedule:
        """Retrieve a schedule (with joined display names) by primary key."""
        valid_id = validate_positive_id(schedule_id, "Schedule ID")
        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(
                BASE_JOIN_SELECT + " WHERE s.schedule_id = ?",
                (valid_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load schedule: {exc}") from exc
        finally:
            conn.close()

        if row is None:
            raise NotFoundError(f"Maintenance schedule with ID {valid_id} was not found.")
        return MaintenanceSchedule.from_row(row)

    def get_all(self, schedule_status: str | None = None) -> list[MaintenanceSchedule]:
        """Return all schedules ordered by due date and odometer."""
        return self.filter_schedules(schedule_status=schedule_status)

    def get_upcoming(self, vehicle_id: int | None = None) -> list[MaintenanceSchedule]:
        """Return all Pending schedules (optionally scoped to one vehicle)."""
        return self.filter_schedules(vehicle_id=vehicle_id, schedule_status="Pending")

    def filter_schedules(
        self,
        vehicle_id: int | None = None,
        category_id: int | None = None,
        provider_id: int | None = None,
        schedule_status: str | None = None,
        keyword: str = "",
    ) -> list[MaintenanceSchedule]:
        """Query schedules using optional, dynamically combined parameterized filters."""
        conditions: list[str] = []
        params: list[object] = []

        if vehicle_id is not None:
            conditions.append("s.vehicle_id = ?")
            params.append(validate_positive_id(vehicle_id, "Vehicle ID"))
        if category_id is not None:
            conditions.append("s.category_id = ?")
            params.append(validate_positive_id(category_id, "Category ID"))
        if provider_id is not None:
            conditions.append("s.provider_id = ?")
            params.append(validate_positive_id(provider_id, "Provider ID"))
        if schedule_status is not None and schedule_status.strip() and schedule_status.lower() != "all":
            valid_status = validate_choice(schedule_status, SCHEDULE_STATUS_SET, "Schedule status")
            conditions.append("s.schedule_status = ?")
            params.append(valid_status)

        cleaned_keyword = (keyword or "").strip()
        if cleaned_keyword:
            pattern = f"%{cleaned_keyword}%"
            conditions.append(
                "("
                "s.title LIKE ? COLLATE NOCASE OR "
                "COALESCE(s.notes, '') LIKE ? COLLATE NOCASE OR "
                "v.plate_number LIKE ? COLLATE NOCASE OR "
                "c.name LIKE ? COLLATE NOCASE OR "
                "COALESCE(p.name, '') LIKE ? COLLATE NOCASE"
                ")"
            )
            params.extend((pattern, pattern, pattern, pattern, pattern))

        sql = BASE_JOIN_SELECT
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        # Put dated schedules first in ascending order, then odometer-only tasks.
        sql += (
            " ORDER BY CASE WHEN s.due_date IS NULL THEN 1 ELSE 0 END, "
            "s.due_date ASC, "
            "CASE WHEN s.due_odometer IS NULL THEN 1 ELSE 0 END, "
            "s.due_odometer ASC"
        )

        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to filter maintenance schedules: {exc}") from exc
        finally:
            conn.close()

        return [MaintenanceSchedule.from_row(row) for row in rows]

    def update(self, schedule: MaintenanceSchedule) -> MaintenanceSchedule:
        """Update an existing maintenance schedule."""
        valid_id = validate_positive_id(schedule.schedule_id, "Schedule ID")
        self.get_by_id(valid_id)
        values = self._validate_schedule_fields(schedule)
        now = current_timestamp_str()

        try:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE maintenance_schedules
                    SET vehicle_id = ?, category_id = ?, provider_id = ?, title = ?,
                        due_date = ?, due_odometer = ?, recurrence_interval_days = ?,
                        recurrence_interval_km = ?, schedule_status = ?, notes = ?,
                        updated_at = ?
                    WHERE schedule_id = ?
                    """,
                    (*values, now, valid_id),
                )
        except sqlite3.IntegrityError as exc:
            if "foreign key" in str(exc).lower():
                raise ConstraintError(
                    "Selected vehicle, category, or service provider does not exist."
                ) from exc
            raise ValidationError(f"Invalid schedule update: {exc}") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update maintenance schedule: {exc}") from exc

        return self.get_by_id(valid_id)

    def update_status(
        self,
        schedule_id: int,
        new_status: str,
        conn: sqlite3.Connection | None = None,
    ) -> None:
        """Update only a schedule's workflow status (supports atomic transactions)."""
        valid_id = validate_positive_id(schedule_id, "Schedule ID")
        status = validate_choice(new_status, SCHEDULE_STATUS_SET, "Schedule status")
        now = current_timestamp_str()

        def _run(active_conn: sqlite3.Connection) -> None:
            cursor = active_conn.execute(
                """
                UPDATE maintenance_schedules
                SET schedule_status = ?, updated_at = ?
                WHERE schedule_id = ?
                """,
                (status, now, valid_id),
            )
            if cursor.rowcount == 0:
                raise NotFoundError(f"Maintenance schedule with ID {valid_id} was not found.")

        try:
            if conn is not None:
                _run(conn)
            else:
                with self.db_manager.transaction() as tx_conn:
                    _run(tx_conn)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update schedule status: {exc}") from exc

    def delete(self, schedule_id: int) -> None:
        """Delete a maintenance schedule (linked records keep history with NULL schedule_id)."""
        valid_id = validate_positive_id(schedule_id, "Schedule ID")
        self.get_by_id(valid_id)

        try:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "DELETE FROM maintenance_schedules WHERE schedule_id = ?",
                    (valid_id,),
                )
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to delete maintenance schedule: {exc}") from exc
