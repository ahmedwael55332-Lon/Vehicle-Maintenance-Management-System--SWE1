-- ============================================================================
-- Vehicle Maintenance Management System (IT301) - SQLite Schema v1.0
-- Matches database/connection.py exactly.
-- Enable foreign key enforcement on every connection before executing queries.
-- ============================================================================

PRAGMA foreign_keys = ON;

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
);

CREATE TABLE IF NOT EXISTS service_categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
        CHECK (length(trim(name)) > 0),
    description TEXT,
    is_default INTEGER NOT NULL DEFAULT 0
        CHECK (is_default IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS service_providers (
    provider_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
        CHECK (length(trim(name)) > 0),
    phone TEXT,
    address TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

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
);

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
);

CREATE INDEX IF NOT EXISTS idx_vehicles_status ON vehicles(status);
CREATE INDEX IF NOT EXISTS idx_schedules_vehicle_status_due
    ON maintenance_schedules(vehicle_id, schedule_status, due_date);
CREATE INDEX IF NOT EXISTS idx_schedules_due_date ON maintenance_schedules(due_date);
CREATE INDEX IF NOT EXISTS idx_records_vehicle_date
    ON maintenance_records(vehicle_id, service_date);
CREATE INDEX IF NOT EXISTS idx_records_category ON maintenance_records(category_id);
CREATE INDEX IF NOT EXISTS idx_records_service_date ON maintenance_records(service_date);

-- Default service categories (idempotent seed)
INSERT OR IGNORE INTO service_categories (name, description, is_default) VALUES
    ('Oil Change', 'Engine oil and oil filter replacement', 1),
    ('Brake Service', 'Brake pads, rotors, fluid inspection, and replacement', 1),
    ('Tire Service', 'Tire rotation, balancing, alignment, and replacement', 1),
    ('Battery', 'Battery testing, charging, and replacement', 1),
    ('General Inspection', 'Periodic safety and multi-point vehicle inspection', 1),
    ('Engine & Drivetrain', 'Spark plugs, belts, timing, and transmission work', 1),
    ('Air & Fluid Filters', 'Air filter, cabin filter, fuel filter, and coolant service', 1),
    ('Electrical & Lighting', 'Headlights, fuses, alternator, and wiring repairs', 1),
    ('Air Conditioning', 'AC inspection, refrigerant recharge, and compressor service', 1),
    ('Other Repair', 'Miscellaneous or uncategorized maintenance tasks', 1);
