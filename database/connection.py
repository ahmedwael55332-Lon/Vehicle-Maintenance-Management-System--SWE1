"""SQLite database connection manager and schema initializer.

Implements the approved 5-table normalized schema (v1.0):
  1. vehicles
  2. service_categories
  3. service_providers
  4. maintenance_schedules
  5. maintenance_records

All foreign keys are strictly enforced via ``PRAGMA foreign_keys = ON``
on every opened connection.
"""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator

from utils.exceptions import DatabaseError
from utils.logger import get_logger

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "maintenance.db"

# Immutable tuple of default service categories seeded on first initialization.
DEFAULT_SERVICE_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("Oil Change", "Engine oil and oil filter replacement"),
    ("Brake Service", "Brake pads, rotors, fluid inspection, and replacement"),
    ("Tire Service", "Tire rotation, balancing, alignment, and replacement"),
    ("Battery", "Battery testing, charging, and replacement"),
    ("General Inspection", "Periodic safety and multi-point vehicle inspection"),
    ("Engine & Drivetrain", "Spark plugs, belts, timing, and transmission work"),
    ("Air & Fluid Filters", "Air filter, cabin filter, fuel filter, and coolant service"),
    ("Electrical & Lighting", "Headlights, fuses, alternator, and wiring repairs"),
    ("Air Conditioning", "AC inspection, refrigerant recharge, and compressor service"),
    ("Other Repair", "Miscellaneous or uncategorized maintenance tasks"),
)

# SQLite DDL statements matching the approved schema v1.0.
SCHEMA_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS vehicles (
        vehicle_id INTEGER PRIMARY KEY AUTOINCREMENT,
        plate_number TEXT NOT NULL UNIQUE COLLATE NOCASE
            CHECK (length(trim(plate_number)) > 0),
        make TEXT NOT NULL
            CHECK (length(trim(make)) > 0),
        model TEXT NOT NULL
            CHECK (length(trim(model)) > 0),
        year INTEGER NOT NULL
            CHECK (year BETWEEN 1900 AND 2100),
        fuel_type TEXT NOT NULL
            CHECK (fuel_type IN ('Gasoline', 'Diesel', 'Hybrid', 'Electric', 'Other')),
        vin TEXT UNIQUE COLLATE NOCASE
            CHECK (vin IS NULL OR length(trim(vin)) > 0),
        current_odometer INTEGER NOT NULL DEFAULT 0
            CHECK (current_odometer >= 0),
        status TEXT NOT NULL DEFAULT 'Active'
            CHECK (status IN ('Active', 'Inactive', 'Sold')),
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS service_categories (
        category_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE COLLATE NOCASE
            CHECK (length(trim(name)) > 0),
        description TEXT,
        is_default INTEGER NOT NULL DEFAULT 0
            CHECK (is_default IN (0, 1)),
        created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS service_providers (
        provider_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE COLLATE NOCASE
            CHECK (length(trim(name)) > 0),
        phone TEXT,
        address TEXT,
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS maintenance_schedules (
        schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
        vehicle_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        provider_id INTEGER,
        title TEXT NOT NULL
            CHECK (length(trim(title)) > 0),
        due_date TEXT
            CHECK (
                due_date IS NULL
                OR due_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
            ),
        due_odometer INTEGER
            CHECK (due_odometer IS NULL OR due_odometer >= 0),
        recurrence_interval_days INTEGER
            CHECK (recurrence_interval_days IS NULL OR recurrence_interval_days > 0),
        recurrence_interval_km INTEGER
            CHECK (recurrence_interval_km IS NULL OR recurrence_interval_km > 0),
        schedule_status TEXT NOT NULL DEFAULT 'Pending'
            CHECK (schedule_status IN ('Pending', 'Completed', 'Cancelled')),
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
        CHECK (due_date IS NOT NULL OR due_odometer IS NOT NULL),
        FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id)
            ON DELETE CASCADE,
        FOREIGN KEY (category_id) REFERENCES service_categories(category_id)
            ON DELETE RESTRICT,
        FOREIGN KEY (provider_id) REFERENCES service_providers(provider_id)
            ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS maintenance_records (
        record_id INTEGER PRIMARY KEY AUTOINCREMENT,
        vehicle_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        provider_id INTEGER,
        schedule_id INTEGER UNIQUE,
        service_date TEXT NOT NULL
            CHECK (service_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
        odometer_at_service INTEGER NOT NULL
            CHECK (odometer_at_service >= 0),
        cost REAL NOT NULL DEFAULT 0.0
            CHECK (cost >= 0),
        description TEXT NOT NULL
            CHECK (length(trim(description)) > 0),
        invoice_ref TEXT,
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
        FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id)
            ON DELETE RESTRICT,
        FOREIGN KEY (category_id) REFERENCES service_categories(category_id)
            ON DELETE RESTRICT,
        FOREIGN KEY (provider_id) REFERENCES service_providers(provider_id)
            ON DELETE SET NULL,
        FOREIGN KEY (schedule_id) REFERENCES maintenance_schedules(schedule_id)
            ON DELETE SET NULL
    )
    """,
    # Approved performance indexes for searches, histories, and reports.
    "CREATE INDEX IF NOT EXISTS idx_vehicles_status ON vehicles(status)",
    """
    CREATE INDEX IF NOT EXISTS idx_schedules_vehicle_status_due
        ON maintenance_schedules(vehicle_id, schedule_status, due_date)
    """,
    "CREATE INDEX IF NOT EXISTS idx_schedules_due_date ON maintenance_schedules(due_date)",
    """
    CREATE INDEX IF NOT EXISTS idx_records_vehicle_date
        ON maintenance_records(vehicle_id, service_date)
    """,
    "CREATE INDEX IF NOT EXISTS idx_records_category ON maintenance_records(category_id)",
    "CREATE INDEX IF NOT EXISTS idx_records_service_date ON maintenance_records(service_date)",
)


class DatabaseManager:
    """Manages SQLite connections, transactions, schema creation, and seed data."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.logger = get_logger()

    def get_connection(self) -> sqlite3.Connection:
        """Open and configure a new SQLite connection with foreign keys enabled."""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.db_path, timeout=10.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            return conn
        except (OSError, sqlite3.Error) as exc:
            self.logger.error("Failed to connect to database at %s: %s", self.db_path, exc)
            raise DatabaseError(f"Unable to connect to the database: {exc}") from exc

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Context manager providing atomic commit on success and rollback on failure."""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize_database(self) -> None:
        """Create all approved tables, indexes, and default categories if missing."""
        try:
            with self.transaction() as conn:
                for statement in SCHEMA_STATEMENTS:
                    conn.execute(statement)

                # Seed built-in service categories without duplicating existing entries.
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO service_categories (name, description, is_default)
                    VALUES (?, ?, 1)
                    """,
                    DEFAULT_SERVICE_CATEGORIES,
                )
            self.logger.info("Database initialized successfully at %s", self.db_path)
        except sqlite3.Error as exc:
            self.logger.error("Database initialization failed: %s", exc)
            raise DatabaseError(f"Failed to initialize the database schema: {exc}") from exc

    def check_connection(self) -> dict[str, object]:
        """Verify database connectivity, foreign-key enforcement, tables, and indexes."""
        conn = self.get_connection()
        try:
            fk_status = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
            sqlite_version = conn.execute("SELECT sqlite_version();").fetchone()[0]
            table_rows = conn.execute(
                """
                SELECT name FROM sqlite_master
                WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            ).fetchall()
            index_rows = conn.execute(
                """
                SELECT name FROM sqlite_master
                WHERE type = 'index' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            ).fetchall()
            category_count = conn.execute(
                "SELECT COUNT(*) FROM service_categories;"
            ).fetchone()[0]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Database connection check failed: {exc}") from exc
        finally:
            conn.close()

        return {
            "db_path": str(self.db_path),
            "sqlite_version": sqlite_version,
            "foreign_keys_enabled": bool(fk_status),
            "tables": [row["name"] for row in table_rows],
            "indexes": [row["name"] for row in index_rows],
            "default_categories_count": category_count,
        }
