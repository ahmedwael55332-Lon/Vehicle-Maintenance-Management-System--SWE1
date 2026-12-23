"""Fictional sample database seeding and reset mechanism for SQLite.

All sample rows are intentionally fictional and clearly tagged so evaluators
and users can distinguish demo data from real records:
  - Plates use the `DEMO-` prefix (e.g., DEMO-101)
  - Providers include the `(Sample)` suffix
  - Invoice references use the `SMP-` prefix
  - Notes include the `[SAMPLE]` marker

Dates are generated relative to `date.today()` so the Dashboard always displays
realistic Overdue, Due Soon, Up to Date, and multi-month expense statistics.
"""

from datetime import date, timedelta
import sqlite3
from typing import Any

from database.connection import DEFAULT_SERVICE_CATEGORIES, DatabaseManager
from utils.date_helpers import current_timestamp_str
from utils.exceptions import DatabaseError
from utils.logger import get_logger

SAMPLE_MARKER = "[SAMPLE]"

# Immutable tuples of 10 fictional sample vehicles.
# Note: DEMO-505 intentionally has NO service history so delete workflows can be demonstrated cleanly.
SAMPLE_VEHICLES: tuple[dict[str, Any], ...] = (
    {
        "plate_number": "DEMO-101",
        "make": "Toyota",
        "model": "Corolla",
        "year": 2021,
        "fuel_type": "Hybrid",
        "vin": "SAMPLE00000000101",
        "current_odometer": 48200,
        "status": "Active",
        "notes": "[SAMPLE] Fictional commuter sedan used for demo alerts and service history.",
    },
    {
        "plate_number": "DEMO-202",
        "make": "Ford",
        "model": "Transit",
        "year": 2020,
        "fuel_type": "Diesel",
        "vin": "SAMPLE00000000202",
        "current_odometer": 96400,
        "status": "Active",
        "notes": "[SAMPLE] Fictional light delivery van with heavy service schedule.",
    },
    {
        "plate_number": "DEMO-303",
        "make": "Honda",
        "model": "CR-V",
        "year": 2022,
        "fuel_type": "Gasoline",
        "vin": "SAMPLE00000000303",
        "current_odometer": 32500,
        "status": "Active",
        "notes": "[SAMPLE] Fictional family SUV with warranty battery replacement.",
    },
    {
        "plate_number": "DEMO-404",
        "make": "Tesla",
        "model": "Model 3",
        "year": 2023,
        "fuel_type": "Electric",
        "vin": "SAMPLE00000000404",
        "current_odometer": 19800,
        "status": "Active",
        "notes": "[SAMPLE] Fictional electric sedan for low-maintenance cost comparison.",
    },
    {
        "plate_number": "DEMO-505",
        "make": "Hyundai",
        "model": "Elantra",
        "year": 2019,
        "fuel_type": "Gasoline",
        "vin": "SAMPLE00000000505",
        "current_odometer": 71300,
        "status": "Inactive",
        "notes": "[SAMPLE] Fictional reserve vehicle with no history (safe to delete in demos).",
    },
    {
        "plate_number": "DEMO-606",
        "make": "Nissan",
        "model": "NV200",
        "year": 2022,
        "fuel_type": "Gasoline",
        "vin": "SAMPLE00000000606",
        "current_odometer": 58900,
        "status": "Active",
        "notes": "[SAMPLE] Fictional compact cargo van for city deliveries.",
    },
    {
        "plate_number": "DEMO-707",
        "make": "Volkswagen",
        "model": "Golf",
        "year": 2021,
        "fuel_type": "Diesel",
        "vin": "SAMPLE00000000707",
        "current_odometer": 64100,
        "status": "Active",
        "notes": "[SAMPLE] Fictional hatchback used for regional site visits.",
    },
    {
        "plate_number": "DEMO-808",
        "make": "Kia",
        "model": "Niro",
        "year": 2023,
        "fuel_type": "Hybrid",
        "vin": "SAMPLE00000000808",
        "current_odometer": 27400,
        "status": "Active",
        "notes": "[SAMPLE] Fictional hybrid crossover assigned to field coordinator.",
    },
    {
        "plate_number": "DEMO-909",
        "make": "Mazda",
        "model": "CX-5",
        "year": 2018,
        "fuel_type": "Gasoline",
        "vin": "SAMPLE00000000909",
        "current_odometer": 112600,
        "status": "Sold",
        "notes": "[SAMPLE] Fictional retired vehicle retained for historical cost audit.",
    },
    {
        "plate_number": "DEMO-1010",
        "make": "Chevrolet",
        "model": "Bolt EUV",
        "year": 2024,
        "fuel_type": "Electric",
        "vin": "SAMPLE00000001010",
        "current_odometer": 11500,
        "status": "Active",
        "notes": "[SAMPLE] Fictional newest fleet EV with low operating cost.",
    },
)

SAMPLE_PROVIDERS: tuple[dict[str, Any], ...] = (
    {
        "name": "Northside Auto Care (Sample)",
        "phone": "555-0101",
        "address": "100 Demo Ave, North District",
        "notes": "[SAMPLE] Fictional general maintenance workshop.",
    },
    {
        "name": "Metro Brake & Tire (Sample)",
        "phone": "555-0142",
        "address": "45 Sample Industrial Rd",
        "notes": "[SAMPLE] Fictional brake, alignment, and tire specialist.",
    },
    {
        "name": "GreenVolt EV Service (Sample)",
        "phone": "555-0199",
        "address": "88 Innovation Pkwy",
        "notes": "[SAMPLE] Fictional hybrid and electric vehicle service center.",
    },
    {
        "name": "Harbor Diesel & Fleet (Sample)",
        "phone": "555-0215",
        "address": "212 Harbor Blvd, Dock 4",
        "notes": "[SAMPLE] Fictional commercial diesel and van service center.",
    },
    {
        "name": "Precision Alignment Hub (Sample)",
        "phone": "555-0268",
        "address": "17 Oakwood Service Plaza",
        "notes": "[SAMPLE] Fictional suspension, steering, and wheel alignment shop.",
    },
    {
        "name": "Eastgate Quick Lube (Sample)",
        "phone": "555-0311",
        "address": "504 Eastgate Commercial Way",
        "notes": "[SAMPLE] Fictional express oil change and filter service station.",
    },
)


def _offset_date(days_from_today: int) -> str:
    """Return an ISO-8601 date string shifted from today."""
    return (date.today() + timedelta(days=days_from_today)).strftime("%Y-%m-%d")


def _build_sample_schedules() -> tuple[dict[str, Any], ...]:
    """Build 16 relative-date schedules covering every urgency and workflow state."""
    return (
        # ---- Overdue (4) ----
        {
            "plate": "DEMO-101",
            "category": "Oil Change",
            "provider": "Northside Auto Care (Sample)",
            "title": "50,000 km Synthetic Oil Change",
            "due_date": _offset_date(-9),
            "due_odometer": 47500,
            "interval_days": 180,
            "interval_km": 7500,
            "status": "Pending",
            "notes": "[SAMPLE] Overdue recurring oil service example.",
        },
        {
            "plate": "DEMO-202",
            "category": "Brake Service",
            "provider": "Metro Brake & Tire (Sample)",
            "title": "Rear Brake Inspection & Fluid Flush",
            "due_date": _offset_date(-4),
            "due_odometer": 96000,
            "interval_days": 365,
            "interval_km": 30000,
            "status": "Pending",
            "notes": "[SAMPLE] Overdue commercial van brake check.",
        },
        {
            "plate": "DEMO-606",
            "category": "Oil Change",
            "provider": "Eastgate Quick Lube (Sample)",
            "title": "60,000 km Express Oil & Filter",
            "due_date": _offset_date(-6),
            "due_odometer": 58500,
            "interval_days": 120,
            "interval_km": 8000,
            "status": "Pending",
            "notes": "[SAMPLE] Overdue city delivery van oil change.",
        },
        {
            "plate": "DEMO-707",
            "category": "Air & Fluid Filters",
            "provider": "Harbor Diesel & Fleet (Sample)",
            "title": "Diesel Fuel Filter Replacement",
            "due_date": _offset_date(-2),
            "due_odometer": 64000,
            "interval_days": 365,
            "interval_km": 20000,
            "status": "Pending",
            "notes": "[SAMPLE] Overdue fuel filter preventive task.",
        },
        # ---- Due Soon (4) ----
        {
            "plate": "DEMO-202",
            "category": "Tire Service",
            "provider": "Metro Brake & Tire (Sample)",
            "title": "Tire Rotation & Wheel Balancing",
            "due_date": _offset_date(5),
            "due_odometer": 96800,
            "interval_days": 120,
            "interval_km": 10000,
            "status": "Pending",
            "notes": "[SAMPLE] Due-soon recurring tire rotation.",
        },
        {
            "plate": "DEMO-303",
            "category": "General Inspection",
            "provider": "Northside Auto Care (Sample)",
            "title": "Annual Safety & Multi-Point Check",
            "due_date": _offset_date(10),
            "due_odometer": None,
            "interval_days": 365,
            "interval_km": None,
            "status": "Pending",
            "notes": "[SAMPLE] Time-only upcoming inspection.",
        },
        {
            "plate": "DEMO-808",
            "category": "Oil Change",
            "provider": "Eastgate Quick Lube (Sample)",
            "title": "Hybrid Synthetic Oil Service",
            "due_date": _offset_date(8),
            "due_odometer": 27800,
            "interval_days": 180,
            "interval_km": 10000,
            "status": "Pending",
            "notes": "[SAMPLE] Due-soon hybrid oil and filter service.",
        },
        {
            "plate": "DEMO-606",
            "category": "Tire Service",
            "provider": "Precision Alignment Hub (Sample)",
            "title": "Front Wheel Alignment Check",
            "due_date": _offset_date(12),
            "due_odometer": 59300,
            "interval_days": 180,
            "interval_km": 15000,
            "status": "Pending",
            "notes": "[SAMPLE] Due-soon alignment check for delivery van.",
        },
        # ---- Up to Date (5) ----
        {
            "plate": "DEMO-101",
            "category": "Air & Fluid Filters",
            "provider": "Northside Auto Care (Sample)",
            "title": "Cabin & Engine Air Filter Swap",
            "due_date": _offset_date(75),
            "due_odometer": 55000,
            "interval_days": 365,
            "interval_km": 15000,
            "status": "Pending",
            "notes": "[SAMPLE] Future scheduled filter replacement.",
        },
        {
            "plate": "DEMO-404",
            "category": "Tire Service",
            "provider": "GreenVolt EV Service (Sample)",
            "title": "EV Tire Tread & Alignment Check",
            "due_date": _offset_date(95),
            "due_odometer": 25000,
            "interval_days": 180,
            "interval_km": 10000,
            "status": "Pending",
            "notes": "[SAMPLE] Up-to-date EV maintenance task.",
        },
        {
            "plate": "DEMO-505",
            "category": "Battery",
            "provider": "Northside Auto Care (Sample)",
            "title": "Reserve Vehicle Battery Test",
            "due_date": _offset_date(45),
            "due_odometer": None,
            "interval_days": None,
            "interval_km": None,
            "status": "Pending",
            "notes": "[SAMPLE] One-time battery check on unused reserve vehicle.",
        },
        {
            "plate": "DEMO-707",
            "category": "Brake Service",
            "provider": "Metro Brake & Tire (Sample)",
            "title": "Front & Rear Brake Pad Audit",
            "due_date": _offset_date(60),
            "due_odometer": 70000,
            "interval_days": 365,
            "interval_km": 25000,
            "status": "Pending",
            "notes": "[SAMPLE] Future scheduled brake inspection.",
        },
        {
            "plate": "DEMO-1010",
            "category": "General Inspection",
            "provider": "GreenVolt EV Service (Sample)",
            "title": "15,000 km First Annual EV Check",
            "due_date": _offset_date(110),
            "due_odometer": 15000,
            "interval_days": 365,
            "interval_km": 15000,
            "status": "Pending",
            "notes": "[SAMPLE] First annual inspection for newest EV.",
        },
        # ---- Completed (2, linked 1-to-1 to historical records) ----
        {
            "plate": "DEMO-101",
            "category": "Brake Service",
            "provider": "Metro Brake & Tire (Sample)",
            "title": "Front Brake Pad Replacement",
            "due_date": _offset_date(-62),
            "due_odometer": 44500,
            "interval_days": None,
            "interval_km": None,
            "status": "Completed",
            "notes": "[SAMPLE] Fulfilled schedule linked to SMP-2026-005.",
        },
        {
            "plate": "DEMO-707",
            "category": "Engine & Drivetrain",
            "provider": "Harbor Diesel & Fleet (Sample)",
            "title": "60,000 km DSG Fluid Service",
            "due_date": _offset_date(-42),
            "due_odometer": 60500,
            "interval_days": 730,
            "interval_km": 60000,
            "status": "Completed",
            "notes": "[SAMPLE] Fulfilled schedule linked to SMP-2026-016.",
        },
        # ---- Cancelled (1) ----
        {
            "plate": "DEMO-303",
            "category": "Air Conditioning",
            "provider": None,
            "title": "Pre-Winter AC Check (Rescheduled)",
            "due_date": _offset_date(-20),
            "due_odometer": None,
            "interval_days": None,
            "interval_km": None,
            "status": "Cancelled",
            "notes": "[SAMPLE] Cancelled schedule example for status filter demos.",
        },
    )


def _build_sample_records() -> tuple[dict[str, Any], ...]:
    """Build 24 chronologically consistent fictional service records across ~11 months."""
    return (
        # ---- DEMO-101 (Toyota Corolla Hybrid) ----
        {
            "plate": "DEMO-101",
            "category": "Oil Change",
            "provider": "Northside Auto Care (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-165),
            "odometer": 39800,
            "cost": 79.50,
            "description": "Synthetic 0W-16 oil change and OEM oil filter replacement",
            "invoice_ref": "SMP-2026-001",
            "notes": "[SAMPLE] Routine interval service.",
        },
        {
            "plate": "DEMO-101",
            "category": "Tire Service",
            "provider": "Metro Brake & Tire (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-120),
            "odometer": 42100,
            "cost": 55.00,
            "description": "Four-wheel tire rotation and pressure calibration",
            "invoice_ref": "SMP-2026-002",
            "notes": "[SAMPLE] Tread depth measured 6mm all around.",
        },
        {
            "plate": "DEMO-101",
            "category": "Brake Service",
            "provider": "Metro Brake & Tire (Sample)",
            "schedule_title": "Front Brake Pad Replacement",
            "service_date": _offset_date(-60),
            "odometer": 44500,
            "cost": 265.00,
            "description": "Replaced front ceramic brake pads and inspected rotors",
            "invoice_ref": "SMP-2026-005",
            "notes": "[SAMPLE] Completed from scheduled maintenance task.",
        },
        {
            "plate": "DEMO-101",
            "category": "Air & Fluid Filters",
            "provider": "Northside Auto Care (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-22),
            "odometer": 46900,
            "cost": 68.25,
            "description": "Engine coolant top-off and cabin air filter replacement",
            "invoice_ref": "SMP-2026-009",
            "notes": "[SAMPLE] Prepared vehicle for seasonal driving.",
        },
        # ---- DEMO-202 (Ford Transit Diesel) ----
        {
            "plate": "DEMO-202",
            "category": "Oil Change",
            "provider": "Harbor Diesel & Fleet (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-145),
            "odometer": 86200,
            "cost": 145.00,
            "description": "Heavy-duty diesel oil change and fuel filter drain",
            "invoice_ref": "SMP-2026-003",
            "notes": "[SAMPLE] Fleet van scheduled diesel service.",
        },
        {
            "plate": "DEMO-202",
            "category": "Engine & Drivetrain",
            "provider": "Harbor Diesel & Fleet (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-88),
            "odometer": 90800,
            "cost": 389.90,
            "description": "Replaced serpentine belt, tensioner pulley, and idler bearing",
            "invoice_ref": "SMP-2026-006",
            "notes": "[SAMPLE] Eliminated cold-start belt squeal.",
        },
        {
            "plate": "DEMO-202",
            "category": "Electrical & Lighting",
            "provider": "Metro Brake & Tire (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-38),
            "odometer": 94100,
            "cost": 112.40,
            "description": "Replaced rear tail-light harness and dual halogen headlamp bulbs",
            "invoice_ref": "SMP-2026-008",
            "notes": "[SAMPLE] Verified all exterior lights and brake signals.",
        },
        {
            "plate": "DEMO-202",
            "category": "Tire Service",
            "provider": "Precision Alignment Hub (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-12),
            "odometer": 95900,
            "cost": 420.00,
            "description": "Installed two commercial load-rated front tires and alignment",
            "invoice_ref": "SMP-2026-011",
            "notes": "[SAMPLE] Front toe corrected within factory spec.",
        },
        # ---- DEMO-303 (Honda CR-V Gasoline) ----
        {
            "plate": "DEMO-303",
            "category": "General Inspection",
            "provider": "Northside Auto Care (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-105),
            "odometer": 27400,
            "cost": 95.00,
            "description": "Mid-year 40-point inspection, wiper blades, and washer fluid",
            "invoice_ref": "SMP-2026-004",
            "notes": "[SAMPLE] No safety issues identified.",
        },
        {
            "plate": "DEMO-303",
            "category": "Battery",
            "provider": None,
            "schedule_title": None,
            "service_date": _offset_date(-48),
            "odometer": 30200,
            "cost": 0.00,
            "description": "Manufacturer warranty 12V battery replacement (no charge)",
            "invoice_ref": "SMP-2026-007",
            "notes": "[SAMPLE] Zero-cost warranty service example.",
        },
        # ---- DEMO-404 (Tesla Model 3 Electric) ----
        {
            "plate": "DEMO-404",
            "category": "Air Conditioning",
            "provider": "GreenVolt EV Service (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-29),
            "odometer": 18200,
            "cost": 128.00,
            "description": "EV cabin HEPA filter replacement and AC evaporator cleaning",
            "invoice_ref": "SMP-2026-010",
            "notes": "[SAMPLE] Improved airflow and eliminated cabin odor.",
        },
        {
            "plate": "DEMO-404",
            "category": "General Inspection",
            "provider": "GreenVolt EV Service (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-5),
            "odometer": 19650,
            "cost": 85.00,
            "description": "EV brake caliper lubrication and suspension bushing inspection",
            "invoice_ref": "SMP-2026-012",
            "notes": "[SAMPLE] Recommended for regenerative-braking vehicles.",
        },
        # ---- DEMO-606 (Nissan NV200 Compact Van) ----
        {
            "plate": "DEMO-606",
            "category": "Oil Change",
            "provider": "Eastgate Quick Lube (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-240),
            "odometer": 46500,
            "cost": 72.00,
            "description": "Full synthetic 5W-30 oil change and drain plug gasket",
            "invoice_ref": "SMP-2026-013",
            "notes": "[SAMPLE] Express service lane visit.",
        },
        {
            "plate": "DEMO-606",
            "category": "Tire Service",
            "provider": "Precision Alignment Hub (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-132),
            "odometer": 52100,
            "cost": 134.50,
            "description": "Four-wheel laser alignment and front tire balancing",
            "invoice_ref": "SMP-2026-014",
            "notes": "[SAMPLE] Corrected mild steering pull to the right.",
        },
        {
            "plate": "DEMO-606",
            "category": "Air Conditioning",
            "provider": "Northside Auto Care (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-34),
            "odometer": 57200,
            "cost": 162.00,
            "description": "AC refrigerant recharge, dye leak test, and valve core swap",
            "invoice_ref": "SMP-2026-015",
            "notes": "[SAMPLE] Vent temp restored to 6C.",
        },
        # ---- DEMO-707 (Volkswagen Golf Diesel) ----
        {
            "plate": "DEMO-707",
            "category": "Engine & Drivetrain",
            "provider": "Harbor Diesel & Fleet (Sample)",
            "schedule_title": "60,000 km DSG Fluid Service",
            "service_date": _offset_date(-40),
            "odometer": 60500,
            "cost": 310.00,
            "description": "DSG dual-clutch transmission fluid and cartridge filter service",
            "invoice_ref": "SMP-2026-016",
            "notes": "[SAMPLE] Completed from scheduled maintenance task.",
        },
        {
            "plate": "DEMO-707",
            "category": "Oil Change",
            "provider": "Eastgate Quick Lube (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-190),
            "odometer": 51800,
            "cost": 98.00,
            "description": "VW 507.00 spec low-ash diesel oil change and filter",
            "invoice_ref": "SMP-2026-017",
            "notes": "[SAMPLE] Approved DPF-safe oil used.",
        },
        {
            "plate": "DEMO-707",
            "category": "Battery",
            "provider": "Harbor Diesel & Fleet (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-15),
            "odometer": 63400,
            "cost": 195.00,
            "description": "Installed AGM start-stop battery and reset battery monitor",
            "invoice_ref": "SMP-2026-018",
            "notes": "[SAMPLE] Previous battery failed cold-crank load test.",
        },
        # ---- DEMO-808 (Kia Niro Hybrid) ----
        {
            "plate": "DEMO-808",
            "category": "Oil Change",
            "provider": "Eastgate Quick Lube (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-155),
            "odometer": 18900,
            "cost": 74.00,
            "description": "Hybrid 0W-20 oil change and multi-point fluid check",
            "invoice_ref": "SMP-2026-019",
            "notes": "[SAMPLE] Routine hybrid maintenance.",
        },
        {
            "plate": "DEMO-808",
            "category": "Air & Fluid Filters",
            "provider": "GreenVolt EV Service (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-54),
            "odometer": 24800,
            "cost": 62.50,
            "description": "Replaced engine intake filter and cabin pollen filter",
            "invoice_ref": "SMP-2026-020",
            "notes": "[SAMPLE] Clean airflow restored.",
        },
        # ---- DEMO-909 (Mazda CX-5 — Sold, Historical Audit) ----
        {
            "plate": "DEMO-909",
            "category": "Brake Service",
            "provider": "Metro Brake & Tire (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-310),
            "odometer": 101200,
            "cost": 345.00,
            "description": "Replaced rear brake pads, rotors, and flushed brake fluid",
            "invoice_ref": "SMP-2026-021",
            "notes": "[SAMPLE] Pre-sale reliability overhaul.",
        },
        {
            "plate": "DEMO-909",
            "category": "Other Repair",
            "provider": "Precision Alignment Hub (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-275),
            "odometer": 108400,
            "cost": 278.00,
            "description": "Replaced worn front sway-bar end links and lower ball joint",
            "invoice_ref": "SMP-2026-022",
            "notes": "[SAMPLE] Resolved front suspension clunk over bumps.",
        },
        {
            "plate": "DEMO-909",
            "category": "Electrical & Lighting",
            "provider": "Northside Auto Care (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-215),
            "odometer": 112100,
            "cost": 154.00,
            "description": "Replaced alternator drive belt and repaired rear hatch sensor",
            "invoice_ref": "SMP-2026-023",
            "notes": "[SAMPLE] Final service logged before vehicle sale.",
        },
        # ---- DEMO-1010 (Chevrolet Bolt EUV Electric) ----
        {
            "plate": "DEMO-1010",
            "category": "Tire Service",
            "provider": "GreenVolt EV Service (Sample)",
            "schedule_title": None,
            "service_date": _offset_date(-18),
            "odometer": 10400,
            "cost": 65.00,
            "description": "First EV tire rotation and torque verification",
            "invoice_ref": "SMP-2026-024",
            "notes": "[SAMPLE] Even wear confirmed across all tires.",
        },
    )


class SampleDataSeeder:
    """Seeds, checks, and resets clearly marked fictional sample data inside SQLite."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager
        self.logger = get_logger()

    def is_database_empty(self) -> bool:
        """Return True only when all four user-data tables contain zero rows."""
        conn = self.db_manager.get_connection()
        try:
            for table_name in (
                "vehicles",
                "service_providers",
                "maintenance_schedules",
                "maintenance_records",
            ):
                count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
                if count > 0:
                    return False
            return True
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to check database emptiness: {exc}") from exc
        finally:
            conn.close()

    def seed_sample_data(self, only_if_empty: bool = False) -> dict[str, Any]:
        """Insert fictional sample data idempotently without duplicating or overwriting user rows."""
        if only_if_empty and not self.is_database_empty():
            return {
                "seeded": False,
                "reason": "Database already contains existing records.",
                "vehicles_added": 0,
                "providers_added": 0,
                "schedules_added": 0,
                "records_added": 0,
            }

        now = current_timestamp_str()
        vehicles_added = 0
        providers_added = 0
        schedules_added = 0
        records_added = 0

        try:
            with self.db_manager.transaction() as conn:
                vehicles_added, providers_added, schedules_added, records_added = (
                    self._insert_sample_rows(conn, now)
                )
        except sqlite3.Error as exc:
            self.logger.error("Sample data seeding failed: %s", exc)
            raise DatabaseError(f"Failed to load sample data: {exc}") from exc

        self.logger.info(
            "Sample data seeded: %d vehicles, %d providers, %d schedules, %d records",
            vehicles_added,
            providers_added,
            schedules_added,
            records_added,
        )
        return {
            "seeded": (vehicles_added + providers_added + schedules_added + records_added) > 0,
            "vehicles_added": vehicles_added,
            "providers_added": providers_added,
            "schedules_added": schedules_added,
            "records_added": records_added,
        }

    def reset_to_sample_data(self) -> dict[str, Any]:
        """Wipe all current user/sample data and reload a clean fictional sample dataset."""
        now = current_timestamp_str()
        try:
            with self.db_manager.transaction() as conn:
                # Delete strictly in child-to-parent order to satisfy FK constraints.
                conn.execute("DELETE FROM maintenance_records")
                conn.execute("DELETE FROM maintenance_schedules")
                conn.execute("DELETE FROM service_providers")
                conn.execute("DELETE FROM vehicles")
                conn.execute("DELETE FROM service_categories WHERE is_default = 0")

                # Re-ensure built-in default categories exist.
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO service_categories (name, description, is_default)
                    VALUES (?, ?, 1)
                    """,
                    DEFAULT_SERVICE_CATEGORIES,
                )

                vehicles_added, providers_added, schedules_added, records_added = (
                    self._insert_sample_rows(conn, now)
                )
        except sqlite3.Error as exc:
            self.logger.error("Sample database reset failed: %s", exc)
            raise DatabaseError(f"Failed to reset database to sample data: {exc}") from exc

        self.logger.info(
            "Database reset to fresh sample data: %d vehicles, %d providers, %d schedules, %d records",
            vehicles_added,
            providers_added,
            schedules_added,
            records_added,
        )
        return {
            "seeded": True,
            "vehicles_added": vehicles_added,
            "providers_added": providers_added,
            "schedules_added": schedules_added,
            "records_added": records_added,
        }

    def _insert_sample_rows(
        self, conn: sqlite3.Connection, timestamp: str
    ) -> tuple[int, int, int, int]:
        """Insert sample vehicles, providers, schedules, and records idempotently."""
        vehicles_added = 0
        providers_added = 0
        schedules_added = 0
        records_added = 0

        # 1. Vehicles (skip any existing plate_number or VIN)
        vehicle_ids: dict[str, int] = {}
        for v in SAMPLE_VEHICLES:
            existing = conn.execute(
                "SELECT vehicle_id FROM vehicles WHERE plate_number = ? COLLATE NOCASE",
                (v["plate_number"],),
            ).fetchone()
            if existing is not None:
                vehicle_ids[v["plate_number"]] = int(existing["vehicle_id"])
                continue
            cursor = conn.execute(
                """
                INSERT INTO vehicles (
                    plate_number, make, model, year, fuel_type,
                    vin, current_odometer, status, notes, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    v["plate_number"],
                    v["make"],
                    v["model"],
                    v["year"],
                    v["fuel_type"],
                    v["vin"],
                    v["current_odometer"],
                    v["status"],
                    v["notes"],
                    timestamp,
                    timestamp,
                ),
            )
            vehicle_ids[v["plate_number"]] = int(cursor.lastrowid)
            vehicles_added += 1

        # 2. Providers
        provider_ids: dict[str, int] = {}
        for p in SAMPLE_PROVIDERS:
            existing = conn.execute(
                "SELECT provider_id FROM service_providers WHERE name = ? COLLATE NOCASE",
                (p["name"],),
            ).fetchone()
            if existing is not None:
                provider_ids[p["name"]] = int(existing["provider_id"])
                continue
            cursor = conn.execute(
                """
                INSERT INTO service_providers (name, phone, address, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (p["name"], p["phone"], p["address"], p["notes"], timestamp, timestamp),
            )
            provider_ids[p["name"]] = int(cursor.lastrowid)
            providers_added += 1

        # 3. Map built-in categories
        category_rows = conn.execute(
            "SELECT category_id, name FROM service_categories"
        ).fetchall()
        category_ids: dict[str, int] = {row["name"]: int(row["category_id"]) for row in category_rows}

        # 4. Schedules (deduplicated by vehicle_id + title)
        schedule_ids: dict[tuple[str, str], int] = {}
        for s in _build_sample_schedules():
            vid = vehicle_ids[s["plate"]]
            cid = category_ids[s["category"]]
            pid = provider_ids[s["provider"]] if s["provider"] else None
            existing = conn.execute(
                """
                SELECT schedule_id FROM maintenance_schedules
                WHERE vehicle_id = ? AND title = ? COLLATE NOCASE
                LIMIT 1
                """,
                (vid, s["title"]),
            ).fetchone()
            if existing is not None:
                schedule_ids[(s["plate"], s["title"])] = int(existing["schedule_id"])
                continue
            cursor = conn.execute(
                """
                INSERT INTO maintenance_schedules (
                    vehicle_id, category_id, provider_id, title,
                    due_date, due_odometer, recurrence_interval_days,
                    recurrence_interval_km, schedule_status, notes,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    vid,
                    cid,
                    pid,
                    s["title"],
                    s["due_date"],
                    s["due_odometer"],
                    s["interval_days"],
                    s["interval_km"],
                    s["status"],
                    s["notes"],
                    timestamp,
                    timestamp,
                ),
            )
            schedule_ids[(s["plate"], s["title"])] = int(cursor.lastrowid)
            schedules_added += 1

        # 5. Maintenance Records & Expenses (deduplicated by invoice_ref)
        for r in _build_sample_records():
            vid = vehicle_ids[r["plate"]]
            cid = category_ids[r["category"]]
            pid = provider_ids[r["provider"]] if r["provider"] else None
            sid = (
                schedule_ids.get((r["plate"], r["schedule_title"]))
                if r["schedule_title"]
                else None
            )

            existing = conn.execute(
                """
                SELECT record_id FROM maintenance_records
                WHERE invoice_ref = ? COLLATE NOCASE
                LIMIT 1
                """,
                (r["invoice_ref"],),
            ).fetchone()
            if existing is not None:
                continue

            # Ensure 1-to-1 schedule link uniqueness even if user modified records earlier.
            if sid is not None:
                linked = conn.execute(
                    "SELECT 1 FROM maintenance_records WHERE schedule_id = ?",
                    (sid,),
                ).fetchone()
                if linked is not None:
                    sid = None

            conn.execute(
                """
                INSERT INTO maintenance_records (
                    vehicle_id, category_id, provider_id, schedule_id,
                    service_date, odometer_at_service, cost, description,
                    invoice_ref, notes, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    vid,
                    cid,
                    pid,
                    sid,
                    r["service_date"],
                    r["odometer"],
                    r["cost"],
                    r["description"],
                    r["invoice_ref"],
                    r["notes"],
                    timestamp,
                    timestamp,
                ),
            )
            records_added += 1

        return vehicles_added, providers_added, schedules_added, records_added
