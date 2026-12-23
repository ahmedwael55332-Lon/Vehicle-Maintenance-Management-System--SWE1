"""SQLite repository for Vehicle Management CRUD and search operations."""

import sqlite3

from database.connection import DatabaseManager
from models.vehicle import Vehicle
from utils.date_helpers import current_timestamp_str
from utils.exceptions import (
    ConstraintError,
    DatabaseError,
    DuplicateRecordError,
    NotFoundError,
    ValidationError,
)
from utils.string_helpers import normalize_optional_text
from utils.validators import (
    VEHICLE_STATUS_SET,
    FUEL_TYPE_SET,
    validate_choice,
    validate_non_negative_int,
    validate_plate_number,
    validate_positive_id,
    validate_required_text,
    validate_vin,
    validate_year,
)


def _translate_integrity_error(exc: sqlite3.IntegrityError, plate: str = "") -> Exception:
    """Translate raw SQLite integrity errors into friendly application exceptions."""
    message = str(exc).lower()
    if "unique" in message:
        if "plate_number" in message:
            return DuplicateRecordError(f"A vehicle with plate number '{plate}' already exists.")
        if "vin" in message:
            return DuplicateRecordError("A vehicle with that VIN already exists.")
        return DuplicateRecordError("A vehicle with the same unique identifier already exists.")
    if "foreign key" in message:
        return ConstraintError(
            "Cannot delete this vehicle because it has existing maintenance history. "
            "Mark it as 'Inactive' or 'Sold' instead."
        )
    return ValidationError(f"Vehicle data violates database rules: {exc}")


class VehicleRepository:
    """Handles all parameterized SQLite operations on the `vehicles` table."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def create(self, vehicle: Vehicle) -> Vehicle:
        """Validate and insert a new vehicle profile."""
        plate = validate_plate_number(vehicle.plate_number)
        make = validate_required_text(vehicle.make, "Make", 80)
        model = validate_required_text(vehicle.model, "Model", 80)
        year = validate_year(vehicle.year)
        fuel_type = validate_choice(vehicle.fuel_type, FUEL_TYPE_SET, "Fuel type")
        vin = validate_vin(vehicle.vin)
        odometer = validate_non_negative_int(vehicle.current_odometer, "Current odometer")
        status = validate_choice(vehicle.status, VEHICLE_STATUS_SET, "Vehicle status")
        notes = normalize_optional_text(vehicle.notes)
        now = current_timestamp_str()

        try:
            with self.db_manager.transaction() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO vehicles (
                        plate_number, make, model, year, fuel_type,
                        vin, current_odometer, status, notes, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (plate, make, model, year, fuel_type, vin, odometer, status, notes, now, now),
                )
                vehicle_id = cursor.lastrowid
        except sqlite3.IntegrityError as exc:
            raise _translate_integrity_error(exc, plate) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to add vehicle: {exc}") from exc

        return self.get_by_id(int(vehicle_id))

    def get_by_id(self, vehicle_id: int) -> Vehicle:
        """Retrieve a single vehicle by primary key."""
        valid_id = validate_positive_id(vehicle_id, "Vehicle ID")
        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM vehicles WHERE vehicle_id = ?",
                (valid_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load vehicle: {exc}") from exc
        finally:
            conn.close()

        if row is None:
            raise NotFoundError(f"Vehicle with ID {valid_id} was not found.")
        return Vehicle.from_row(row)

    def get_by_plate(self, plate_number: str) -> Vehicle | None:
        """Look up a vehicle by normalized plate number (returns None if not found)."""
        plate = validate_plate_number(plate_number)
        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM vehicles WHERE plate_number = ? COLLATE NOCASE",
                (plate,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to search vehicle by plate: {exc}") from exc
        finally:
            conn.close()

        return Vehicle.from_row(row) if row is not None else None

    def get_all(self, status: str | None = None) -> list[Vehicle]:
        """Return all vehicles, optionally filtered by lifecycle status."""
        params: list[object] = []
        query = "SELECT * FROM vehicles"
        if status is not None and status.strip():
            valid_status = validate_choice(status, VEHICLE_STATUS_SET, "Vehicle status")
            query += " WHERE status = ?"
            params.append(valid_status)
        query += " ORDER BY plate_number ASC"

        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(query, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load vehicles: {exc}") from exc
        finally:
            conn.close()

        return [Vehicle.from_row(row) for row in rows]

    def search(self, query_text: str = "", status: str | None = None) -> list[Vehicle]:
        """Case-insensitive search across plate, make, model, year, and VIN."""
        conditions: list[str] = []
        params: list[object] = []

        cleaned_query = (query_text or "").strip()
        if cleaned_query:
            pattern = f"%{cleaned_query}%"
            conditions.append(
                "("
                "plate_number LIKE ? COLLATE NOCASE OR "
                "make LIKE ? COLLATE NOCASE OR "
                "model LIKE ? COLLATE NOCASE OR "
                "CAST(year AS TEXT) LIKE ? OR "
                "COALESCE(vin, '') LIKE ? COLLATE NOCASE"
                ")"
            )
            params.extend((pattern, pattern, pattern, pattern, pattern))

        if status is not None and status.strip() and status.strip().lower() != "all":
            valid_status = validate_choice(status, VEHICLE_STATUS_SET, "Vehicle status")
            conditions.append("status = ?")
            params.append(valid_status)

        sql = "SELECT * FROM vehicles"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY plate_number ASC"

        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to search vehicles: {exc}") from exc
        finally:
            conn.close()

        return [Vehicle.from_row(row) for row in rows]

    def update(self, vehicle: Vehicle, allow_odometer_decrease: bool = False) -> Vehicle:
        """Validate and update an existing vehicle profile."""
        valid_id = validate_positive_id(vehicle.vehicle_id, "Vehicle ID")
        existing = self.get_by_id(valid_id)

        plate = validate_plate_number(vehicle.plate_number)
        make = validate_required_text(vehicle.make, "Make", 80)
        model = validate_required_text(vehicle.model, "Model", 80)
        year = validate_year(vehicle.year)
        fuel_type = validate_choice(vehicle.fuel_type, FUEL_TYPE_SET, "Fuel type")
        vin = validate_vin(vehicle.vin)
        odometer = validate_non_negative_int(vehicle.current_odometer, "Current odometer")
        status = validate_choice(vehicle.status, VEHICLE_STATUS_SET, "Vehicle status")
        notes = normalize_optional_text(vehicle.notes)

        if odometer < existing.current_odometer and not allow_odometer_decrease:
            raise ValidationError(
                f"New odometer reading ({odometer:,}) cannot be lower than the current reading "
                f"({existing.current_odometer:,})."
            )

        now = current_timestamp_str()
        try:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE vehicles
                    SET plate_number = ?, make = ?, model = ?, year = ?,
                        fuel_type = ?, vin = ?, current_odometer = ?,
                        status = ?, notes = ?, updated_at = ?
                    WHERE vehicle_id = ?
                    """,
                    (
                        plate, make, model, year, fuel_type, vin,
                        odometer, status, notes, now, valid_id,
                    ),
                )
        except sqlite3.IntegrityError as exc:
            raise _translate_integrity_error(exc, plate) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update vehicle: {exc}") from exc

        return self.get_by_id(valid_id)

    def update_odometer(
        self,
        vehicle_id: int,
        new_odometer: int,
        conn: sqlite3.Connection | None = None,
    ) -> None:
        """Update a vehicle's odometer reading (supports participating in an outer transaction)."""
        valid_id = validate_positive_id(vehicle_id, "Vehicle ID")
        odometer = validate_non_negative_int(new_odometer, "Current odometer")
        now = current_timestamp_str()

        def _run(active_conn: sqlite3.Connection) -> None:
            cursor = active_conn.execute(
                """
                UPDATE vehicles
                SET current_odometer = ?, updated_at = ?
                WHERE vehicle_id = ?
                """,
                (odometer, now, valid_id),
            )
            if cursor.rowcount == 0:
                raise NotFoundError(f"Vehicle with ID {valid_id} was not found.")

        try:
            if conn is not None:
                _run(conn)
            else:
                with self.db_manager.transaction() as tx_conn:
                    _run(tx_conn)
        except sqlite3.IntegrityError as exc:
            raise ValidationError(f"Invalid odometer update: {exc}") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update vehicle odometer: {exc}") from exc

    def delete(self, vehicle_id: int) -> None:
        """Delete a vehicle if it has no linked service history (enforced by FK RESTRICT)."""
        valid_id = validate_positive_id(vehicle_id, "Vehicle ID")
        # Confirm existence first so missing IDs raise NotFoundError instead of silently succeeding.
        self.get_by_id(valid_id)

        try:
            with self.db_manager.transaction() as conn:
                conn.execute("DELETE FROM vehicles WHERE vehicle_id = ?", (valid_id,))
        except sqlite3.IntegrityError as exc:
            raise _translate_integrity_error(exc) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to delete vehicle: {exc}") from exc

    def count_by_status(self) -> dict[str, int]:
        """Return vehicle counts grouped by status plus an overall total."""
        counts: dict[str, int] = {"Active": 0, "Inactive": 0, "Sold": 0, "Total": 0}
        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(
                "SELECT status, COUNT(*) AS cnt FROM vehicles GROUP BY status"
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to count vehicles: {exc}") from exc
        finally:
            conn.close()

        for row in rows:
            counts[row["status"]] = row["cnt"]
            counts["Total"] += row["cnt"]
        return counts
