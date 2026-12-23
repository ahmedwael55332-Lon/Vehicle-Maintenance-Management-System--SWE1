"""SQLite repository for Maintenance Records, Service History, Filtering, and Expenses."""

import sqlite3

from database.connection import DatabaseManager
from models.maintenance_record import MaintenanceRecord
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
    validate_cost,
    validate_date_range,
    validate_iso_date,
    validate_non_negative_int,
    validate_optional_id,
    validate_positive_id,
    validate_required_text,
)

BASE_JOIN_SELECT = """
    SELECT
        r.*,
        v.plate_number,
        v.make,
        v.model,
        c.name AS category_name,
        p.name AS provider_name
    FROM maintenance_records r
    INNER JOIN vehicles v ON r.vehicle_id = v.vehicle_id
    INNER JOIN service_categories c ON r.category_id = c.category_id
    LEFT JOIN service_providers p ON r.provider_id = p.provider_id
"""


class MaintenanceRecordRepository:
    """Handles CRUD, filtering, service history, and expense aggregation on `maintenance_records`."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def _validate_record_fields(self, record: MaintenanceRecord) -> tuple:
        """Validate all record inputs before SQL execution."""
        vehicle_id = validate_positive_id(record.vehicle_id, "Vehicle")
        category_id = validate_positive_id(record.category_id, "Service category")
        provider_id = validate_optional_id(record.provider_id, "Service provider")
        schedule_id = validate_optional_id(record.schedule_id, "Schedule")
        service_date = validate_iso_date(record.service_date, "Service date", allow_future=False)
        odometer = validate_non_negative_int(record.odometer_at_service, "Odometer at service")
        cost = validate_cost(record.cost, "Service cost")
        description = validate_required_text(record.description, "Service description", 500)
        invoice_ref = normalize_optional_text(record.invoice_ref)
        notes = normalize_optional_text(record.notes)

        return (
            vehicle_id,
            category_id,
            provider_id,
            schedule_id,
            service_date,
            odometer,
            cost,
            description,
            invoice_ref,
            notes,
        )

    def _translate_integrity_error(self, exc: sqlite3.IntegrityError) -> Exception:
        message = str(exc).lower()
        if "unique" in message and "schedule_id" in message:
            return DuplicateRecordError(
                "This maintenance schedule has already been fulfilled by another service record."
            )
        if "foreign key" in message:
            return ConstraintError(
                "Selected vehicle, category, provider, or schedule does not exist."
            )
        return ValidationError(f"Maintenance record violates database rules: {exc}")

    # ------------------------------------------------------------------
    # CRUD Operations
    # ------------------------------------------------------------------

    def create(
        self,
        record: MaintenanceRecord,
        conn: sqlite3.Connection | None = None,
    ) -> MaintenanceRecord:
        """Insert a completed maintenance record (supports outer transactions)."""
        values = self._validate_record_fields(record)
        now = current_timestamp_str()

        def _insert(active_conn: sqlite3.Connection) -> int:
            cursor = active_conn.execute(
                """
                INSERT INTO maintenance_records (
                    vehicle_id, category_id, provider_id, schedule_id,
                    service_date, odometer_at_service, cost, description,
                    invoice_ref, notes, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (*values, now, now),
            )
            return int(cursor.lastrowid)

        try:
            if conn is not None:
                record_id = _insert(conn)
                row = conn.execute(
                    BASE_JOIN_SELECT + " WHERE r.record_id = ?",
                    (record_id,),
                ).fetchone()
                return MaintenanceRecord.from_row(row)

            with self.db_manager.transaction() as tx_conn:
                record_id = _insert(tx_conn)
        except sqlite3.IntegrityError as exc:
            raise self._translate_integrity_error(exc) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to save maintenance record: {exc}") from exc

        return self.get_by_id(record_id)

    def get_by_id(self, record_id: int) -> MaintenanceRecord:
        """Retrieve a single maintenance record with joined display names."""
        valid_id = validate_positive_id(record_id, "Record ID")
        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(
                BASE_JOIN_SELECT + " WHERE r.record_id = ?",
                (valid_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load maintenance record: {exc}") from exc
        finally:
            conn.close()

        if row is None:
            raise NotFoundError(f"Maintenance record with ID {valid_id} was not found.")
        return MaintenanceRecord.from_row(row)

    def get_all(self, limit: int | None = None) -> list[MaintenanceRecord]:
        """Return all maintenance records ordered newest first (with optional row limit)."""
        sql = BASE_JOIN_SELECT + " ORDER BY r.service_date DESC, r.record_id DESC"
        params: tuple[object, ...] = ()
        if limit is not None:
            valid_limit = validate_positive_id(limit, "Limit")
            sql += " LIMIT ?"
            params = (valid_limit,)

        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(sql, params).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load maintenance records: {exc}") from exc
        finally:
            conn.close()

        return [MaintenanceRecord.from_row(row) for row in rows]

    def update(self, record: MaintenanceRecord) -> MaintenanceRecord:
        """Validate and update an existing maintenance record."""
        valid_id = validate_positive_id(record.record_id, "Record ID")
        self.get_by_id(valid_id)
        values = self._validate_record_fields(record)
        now = current_timestamp_str()

        try:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE maintenance_records
                    SET vehicle_id = ?, category_id = ?, provider_id = ?, schedule_id = ?,
                        service_date = ?, odometer_at_service = ?, cost = ?, description = ?,
                        invoice_ref = ?, notes = ?, updated_at = ?
                    WHERE record_id = ?
                    """,
                    (*values, now, valid_id),
                )
        except sqlite3.IntegrityError as exc:
            raise self._translate_integrity_error(exc) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update maintenance record: {exc}") from exc

        return self.get_by_id(valid_id)

    def delete(self, record_id: int) -> None:
        """Remove a maintenance record by primary key."""
        valid_id = validate_positive_id(record_id, "Record ID")
        self.get_by_id(valid_id)

        try:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "DELETE FROM maintenance_records WHERE record_id = ?",
                    (valid_id,),
                )
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to delete maintenance record: {exc}") from exc

    # ------------------------------------------------------------------
    # Search, Filtering & Service History
    # ------------------------------------------------------------------

    def filter_records(
        self,
        vehicle_id: int | None = None,
        category_id: int | None = None,
        provider_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        min_cost: float | str | None = None,
        max_cost: float | str | None = None,
        keyword: str = "",
        newest_first: bool = True,
    ) -> list[MaintenanceRecord]:
        """Dynamically filter maintenance records using safe parameterized SQL."""
        conditions, params = self._build_filter_clause(
            vehicle_id=vehicle_id,
            category_id=category_id,
            provider_id=provider_id,
            start_date=start_date,
            end_date=end_date,
            min_cost=min_cost,
            max_cost=max_cost,
            keyword=keyword,
        )

        direction = "DESC" if newest_first else "ASC"
        sql = BASE_JOIN_SELECT
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += f" ORDER BY r.service_date {direction}, r.odometer_at_service {direction}, r.record_id {direction}"

        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to filter maintenance records: {exc}") from exc
        finally:
            conn.close()

        return [MaintenanceRecord.from_row(row) for row in rows]

    def get_vehicle_history(
        self,
        vehicle_id: int,
        newest_first: bool = True,
    ) -> list[MaintenanceRecord]:
        """Return chronological service history for a single vehicle."""
        return self.filter_records(vehicle_id=vehicle_id, newest_first=newest_first)

    def get_vehicle_history_summary(self, vehicle_id: int) -> dict[str, object]:
        """Return summary metrics for one vehicle's service history panel."""
        valid_id = validate_positive_id(vehicle_id, "Vehicle ID")
        records = self.get_vehicle_history(valid_id, newest_first=True)
        unique_categories = {record.category_name for record in records if record.category_name}
        total_cost = round(sum(record.cost for record in records), 2)

        return {
            "vehicle_id": valid_id,
            "total_services": len(records),
            "last_service_date": records[0].service_date if records else None,
            "total_cost": total_cost,
            "average_cost": round(total_cost / len(records), 2) if records else 0.0,
            "unique_categories": sorted(unique_categories),
        }

    def find_potential_duplicate(
        self,
        vehicle_id: int,
        category_id: int,
        service_date: str,
        odometer_at_service: int,
        cost: float,
    ) -> MaintenanceRecord | None:
        """Check if an identical service entry already exists (guards double-click saves)."""
        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(
                BASE_JOIN_SELECT
                + """
                WHERE r.vehicle_id = ?
                  AND r.category_id = ?
                  AND r.service_date = ?
                  AND r.odometer_at_service = ?
                  AND ABS(r.cost - ?) < 0.001
                LIMIT 1
                """,
                (vehicle_id, category_id, service_date, odometer_at_service, cost),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to check for duplicate records: {exc}") from exc
        finally:
            conn.close()

        return MaintenanceRecord.from_row(row) if row is not None else None

    # ------------------------------------------------------------------
    # Expense Tracking & Aggregations
    # ------------------------------------------------------------------

    def get_expense_summary(
        self,
        vehicle_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, float | int]:
        """Compute total, count, average, min, and max maintenance expenses."""
        conditions, params = self._build_filter_clause(
            vehicle_id=vehicle_id,
            start_date=start_date,
            end_date=end_date,
        )
        sql = """
            SELECT
                COUNT(*) AS service_count,
                COALESCE(SUM(r.cost), 0.0) AS total_cost,
                COALESCE(AVG(r.cost), 0.0) AS average_cost,
                COALESCE(MIN(r.cost), 0.0) AS min_cost,
                COALESCE(MAX(r.cost), 0.0) AS max_cost
            FROM maintenance_records r
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)

        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(sql, tuple(params)).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to calculate expense summary: {exc}") from exc
        finally:
            conn.close()

        return {
            "service_count": int(row["service_count"]),
            "total_cost": round(float(row["total_cost"]), 2),
            "average_cost": round(float(row["average_cost"]), 2),
            "min_cost": round(float(row["min_cost"]), 2),
            "max_cost": round(float(row["max_cost"]), 2),
        }

    def get_expenses_by_category(
        self,
        vehicle_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, float]:
        """Return total maintenance spending grouped by service category name."""
        conditions, params = self._build_filter_clause(
            vehicle_id=vehicle_id,
            start_date=start_date,
            end_date=end_date,
        )
        sql = """
            SELECT c.name AS category_name, COALESCE(SUM(r.cost), 0.0) AS total_cost
            FROM maintenance_records r
            INNER JOIN service_categories c ON r.category_id = c.category_id
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " GROUP BY c.category_id, c.name ORDER BY total_cost DESC, c.name ASC"

        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to aggregate expenses by category: {exc}") from exc
        finally:
            conn.close()

        return {row["category_name"]: round(float(row["total_cost"]), 2) for row in rows}

    def get_expenses_by_vehicle(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> list[dict[str, object]]:
        """Return total spending and service count per vehicle."""
        conditions, params = self._build_filter_clause(
            start_date=start_date,
            end_date=end_date,
        )
        sql = """
            SELECT
                v.vehicle_id,
                v.plate_number,
                v.make,
                v.model,
                COUNT(r.record_id) AS service_count,
                COALESCE(SUM(r.cost), 0.0) AS total_cost
            FROM maintenance_records r
            INNER JOIN vehicles v ON r.vehicle_id = v.vehicle_id
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " GROUP BY v.vehicle_id, v.plate_number, v.make, v.model ORDER BY total_cost DESC"

        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to aggregate expenses by vehicle: {exc}") from exc
        finally:
            conn.close()

        return [
            {
                "vehicle_id": row["vehicle_id"],
                "plate_number": row["plate_number"],
                "vehicle_label": f"{row['plate_number']} - {row['make']} {row['model']}",
                "service_count": int(row["service_count"]),
                "total_cost": round(float(row["total_cost"]), 2),
            }
            for row in rows
        ]

    def get_expenses_by_month(
        self,
        vehicle_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, float]:
        """Return total maintenance spending grouped by YYYY-MM period."""
        conditions, params = self._build_filter_clause(
            vehicle_id=vehicle_id,
            start_date=start_date,
            end_date=end_date,
        )
        sql = """
            SELECT substr(r.service_date, 1, 7) AS period, COALESCE(SUM(r.cost), 0.0) AS total_cost
            FROM maintenance_records r
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " GROUP BY period ORDER BY period ASC"

        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to aggregate expenses by month: {exc}") from exc
        finally:
            conn.close()

        return {row["period"]: round(float(row["total_cost"]), 2) for row in rows}

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _build_filter_clause(
        self,
        vehicle_id: int | None = None,
        category_id: int | None = None,
        provider_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        min_cost: float | str | None = None,
        max_cost: float | str | None = None,
        keyword: str = "",
    ) -> tuple[list[str], list[object]]:
        """Build parameterized SQL WHERE conditions safely from optional filters."""
        conditions: list[str] = []
        params: list[object] = []

        if vehicle_id is not None:
            conditions.append("r.vehicle_id = ?")
            params.append(validate_positive_id(vehicle_id, "Vehicle ID"))
        if category_id is not None:
            conditions.append("r.category_id = ?")
            params.append(validate_positive_id(category_id, "Category ID"))
        if provider_id is not None:
            conditions.append("r.provider_id = ?")
            params.append(validate_positive_id(provider_id, "Provider ID"))

        valid_start, valid_end = validate_date_range(start_date, end_date)
        if valid_start is not None:
            conditions.append("r.service_date >= ?")
            params.append(valid_start)
        if valid_end is not None:
            conditions.append("r.service_date <= ?")
            params.append(valid_end)

        parsed_min = validate_cost(min_cost, "Minimum cost") if min_cost not in (None, "") else None
        parsed_max = validate_cost(max_cost, "Maximum cost") if max_cost not in (None, "") else None
        if parsed_min is not None and parsed_max is not None and parsed_min > parsed_max:
            raise ValidationError("Minimum cost cannot be greater than maximum cost.")
        if parsed_min is not None:
            conditions.append("r.cost >= ?")
            params.append(parsed_min)
        if parsed_max is not None:
            conditions.append("r.cost <= ?")
            params.append(parsed_max)

        cleaned_keyword = (keyword or "").strip()
        if cleaned_keyword:
            pattern = f"%{cleaned_keyword}%"
            conditions.append(
                "("
                "r.description LIKE ? COLLATE NOCASE OR "
                "COALESCE(r.invoice_ref, '') LIKE ? COLLATE NOCASE OR "
                "COALESCE(r.notes, '') LIKE ? COLLATE NOCASE OR "
                "v.plate_number LIKE ? COLLATE NOCASE OR "
                "c.name LIKE ? COLLATE NOCASE OR "
                "COALESCE(p.name, '') LIKE ? COLLATE NOCASE"
                ")"
            )
            params.extend((pattern, pattern, pattern, pattern, pattern, pattern))

        return conditions, params
