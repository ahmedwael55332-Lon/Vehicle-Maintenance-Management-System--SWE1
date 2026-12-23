"""Automated tests verifying SQLite connection, schema v1.0, and constraints."""

from pathlib import Path
import sqlite3
import tempfile
import unittest

from database.connection import DEFAULT_SERVICE_CATEGORIES, DatabaseManager


class TestDatabaseInitialization(unittest.TestCase):
    """Tests for DatabaseManager setup, tables, indexes, and integrity rules."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_maintenance.db"
        self.db_manager = DatabaseManager(self.db_path)
        self.db_manager.initialize_database()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_connection_tables_indexes_and_seed(self) -> None:
        status = self.db_manager.check_connection()
        self.assertTrue(status["foreign_keys_enabled"])
        self.assertEqual(
            status["tables"],
            [
                "maintenance_records",
                "maintenance_schedules",
                "service_categories",
                "service_providers",
                "vehicles",
            ],
        )
        self.assertEqual(len(status["indexes"]), 6)
        self.assertEqual(status["default_categories_count"], len(DEFAULT_SERVICE_CATEGORIES))

    def test_initialize_is_idempotent(self) -> None:
        # Running initialization a second time must not duplicate seed categories.
        self.db_manager.initialize_database()
        status = self.db_manager.check_connection()
        self.assertEqual(status["default_categories_count"], len(DEFAULT_SERVICE_CATEGORIES))

    def test_standalone_schema_sql_matches_initializer(self) -> None:
        schema_path = Path(__file__).resolve().parent.parent / "database" / "schema.sql"
        self.assertTrue(schema_path.exists())
        sql_script = schema_path.read_text(encoding="utf-8")

        sql_db_path = Path(self.temp_dir.name) / "from_script.db"
        conn = sqlite3.connect(sql_db_path)
        try:
            conn.executescript(sql_script)
            script_tables = [
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
                ).fetchall()
            ]
            script_indexes = [
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%' ORDER BY name"
                ).fetchall()
            ]
            seed_count = conn.execute("SELECT COUNT(*) FROM service_categories").fetchone()[0]
        finally:
            conn.close()

        status = self.db_manager.check_connection()
        self.assertEqual(script_tables, status["tables"])
        self.assertEqual(script_indexes, status["indexes"])
        self.assertEqual(seed_count, status["default_categories_count"])

    def test_unique_plate_and_nullable_vin(self) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO vehicles (plate_number, make, model, year, fuel_type, vin)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("ABC-123", "Toyota", "Corolla", 2020, "Gasoline", None),
            )
            # Second vehicle with NULL VIN should succeed.
            conn.execute(
                """
                INSERT INTO vehicles (plate_number, make, model, year, fuel_type, vin)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("XYZ-789", "Honda", "Civic", 2021, "Hybrid", None),
            )

        # Duplicate plate differing only in case must fail (COLLATE NOCASE).
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO vehicles (plate_number, make, model, year, fuel_type)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    ("abc-123", "Ford", "Focus", 2019, "Gasoline"),
                )

    def test_foreign_key_restrict_and_unique_schedule_link(self) -> None:
        with self.db_manager.transaction() as conn:
            vehicle_id = conn.execute(
                """
                INSERT INTO vehicles (plate_number, make, model, year, fuel_type, current_odometer)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("FLEET-01", "Nissan", "NV200", 2022, "Diesel", 15000),
            ).lastrowid
            category_id = conn.execute(
                "SELECT category_id FROM service_categories WHERE name = ?",
                ("Oil Change",),
            ).fetchone()["category_id"]
            schedule_id = conn.execute(
                """
                INSERT INTO maintenance_schedules (vehicle_id, category_id, title, due_odometer)
                VALUES (?, ?, ?, ?)
                """,
                (vehicle_id, category_id, "20,000 km Oil Change", 20000),
            ).lastrowid
            conn.execute(
                """
                INSERT INTO maintenance_records
                    (vehicle_id, category_id, schedule_id, service_date, odometer_at_service, cost, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (vehicle_id, category_id, schedule_id, "2026-12-01", 15000, 75.50, "Synthetic oil change"),
            )

        # Deleting a vehicle with service history must be blocked (ON DELETE RESTRICT).
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db_manager.transaction() as conn:
                conn.execute("DELETE FROM vehicles WHERE vehicle_id = ?", (vehicle_id,))

        # Linking a second record to the same schedule_id must be blocked (UNIQUE).
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO maintenance_records
                        (vehicle_id, category_id, schedule_id, service_date, odometer_at_service, cost, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (vehicle_id, category_id, schedule_id, "2026-12-02", 15050, 10.00, "Duplicate link"),
                )

    def test_schedule_requires_date_or_odometer_and_valid_date_format(self) -> None:
        with self.db_manager.transaction() as conn:
            vehicle_id = conn.execute(
                """
                INSERT INTO vehicles (plate_number, make, model, year, fuel_type)
                VALUES (?, ?, ?, ?, ?)
                """,
                ("TEST-01", "Mazda", "3", 2023, "Gasoline"),
            ).lastrowid
            category_id = conn.execute(
                "SELECT category_id FROM service_categories WHERE name = ?",
                ("Brake Service",),
            ).fetchone()["category_id"]

        # Both due_date and due_odometer NULL must fail.
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO maintenance_schedules (vehicle_id, category_id, title)
                    VALUES (?, ?, ?)
                    """,
                    (vehicle_id, category_id, "Missing trigger"),
                )

        # Invalid date format must fail GLOB check.
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO maintenance_schedules (vehicle_id, category_id, title, due_date)
                    VALUES (?, ?, ?, ?)
                    """,
                    (vehicle_id, category_id, "Bad date format", "23/12/2026"),
                )

    def test_blank_text_and_negative_cost_rejected(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO vehicles (plate_number, make, model, year, fuel_type)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    ("   ", "Toyota", "Yaris", 2020, "Gasoline"),
                )

        with self.db_manager.transaction() as conn:
            vehicle_id = conn.execute(
                """
                INSERT INTO vehicles (plate_number, make, model, year, fuel_type)
                VALUES (?, ?, ?, ?, ?)
                """,
                ("COST-01", "Hyundai", "Elantra", 2021, "Gasoline"),
            ).lastrowid
            category_id = conn.execute(
                "SELECT category_id FROM service_categories WHERE name = ?",
                ("Battery",),
            ).fetchone()["category_id"]

        with self.assertRaises(sqlite3.IntegrityError):
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO maintenance_records
                        (vehicle_id, category_id, service_date, odometer_at_service, cost, description)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (vehicle_id, category_id, "2026-12-10", 30000, -5.0, "Negative cost test"),
                )


if __name__ == "__main__":
    unittest.main()
