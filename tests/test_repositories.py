"""Integration tests for all five SQLite repositories (CRUD, search, history, expenses)."""

from pathlib import Path
import tempfile
import unittest

from database.category_repository import CategoryRepository
from database.connection import DatabaseManager
from database.provider_repository import ProviderRepository
from database.record_repository import MaintenanceRecordRepository
from database.schedule_repository import ScheduleRepository
from database.vehicle_repository import VehicleRepository
from models.category import ServiceCategory
from models.maintenance_record import MaintenanceRecord
from models.provider import ServiceProvider
from models.schedule import MaintenanceSchedule
from models.vehicle import Vehicle
from utils.exceptions import (
    ConstraintError,
    DuplicateRecordError,
    NotFoundError,
    ValidationError,
)


class TestRepositories(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_repos.db"
        self.db_manager = DatabaseManager(self.db_path)
        self.db_manager.initialize_database()

        self.vehicles = VehicleRepository(self.db_manager)
        self.categories = CategoryRepository(self.db_manager)
        self.providers = ProviderRepository(self.db_manager)
        self.schedules = ScheduleRepository(self.db_manager)
        self.records = MaintenanceRecordRepository(self.db_manager)

        # Seed two vehicles and one provider for tests.
        self.v1 = self.vehicles.create(
            Vehicle(
                plate_number=" abc - 101 ",
                make="Toyota",
                model="Corolla",
                year=2021,
                fuel_type="Gasoline",
                current_odometer=40000,
                vin="1hgbh41jxmn109186",
            )
        )
        self.v2 = self.vehicles.create(
            Vehicle(
                plate_number="FLT-202",
                make="Ford",
                model="Transit",
                year=2022,
                fuel_type="Diesel",
                current_odometer=85000,
            )
        )
        self.provider = self.providers.create(
            ServiceProvider(name="City Auto Care", phone="555-0101", address="Main St")
        )
        self.oil_cat = self.categories.get_by_name("Oil Change")
        self.brake_cat = self.categories.get_by_name("Brake Service")
        self.tire_cat = self.categories.get_by_name("Tire Service")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_vehicle_crud_search_and_validation(self) -> None:
        # Plate and VIN normalized on create.
        self.assertEqual(self.v1.plate_number, "ABC-101")
        self.assertEqual(self.v1.vin, "1HGBH41JXMN109186")
        self.assertEqual(self.v1.plate_prefix, "ABC")

        # Duplicate plate (case-insensitive) raises DuplicateRecordError.
        with self.assertRaises(DuplicateRecordError):
            self.vehicles.create(
                Vehicle(
                    plate_number="abc-101",
                    make="Honda",
                    model="Civic",
                    year=2020,
                    fuel_type="Gasoline",
                )
            )

        # Search by keyword & SQL injection attempt returns safe results.
        self.assertEqual(len(self.vehicles.search("corolla")), 1)
        self.assertEqual(len(self.vehicles.search("2022")), 1)
        self.assertEqual(self.vehicles.search("' OR '1'='1"), [])

        # Odometer decrease blocked unless explicitly allowed.
        self.v1.current_odometer = 39000
        with self.assertRaises(ValidationError):
            self.vehicles.update(self.v1)

        # Valid update succeeds.
        self.v1.current_odometer = 42500
        self.v1.status = "Active"
        updated = self.vehicles.update(self.v1)
        self.assertEqual(updated.current_odometer, 42500)
        self.assertEqual(self.vehicles.count_by_status()["Total"], 2)

        # Delete vehicle with no history succeeds.
        self.vehicles.delete(self.v2.vehicle_id)
        with self.assertRaises(NotFoundError):
            self.vehicles.get_by_id(self.v2.vehicle_id)

    def test_category_and_provider_rules(self) -> None:
        # Cannot delete built-in default category.
        with self.assertRaises(ConstraintError):
            self.categories.delete(self.oil_cat.category_id)

        # Custom category full CRUD.
        custom = self.categories.create(
            ServiceCategory(name="Windshield Care", description="Wipers and glass")
        )
        custom.description = "Wipers, glass chips, and tint"
        updated_cat = self.categories.update(custom)
        self.assertEqual(updated_cat.description, "Wipers, glass chips, and tint")
        self.categories.delete(custom.category_id)

        # Duplicate provider rejected.
        with self.assertRaises(DuplicateRecordError):
            self.providers.create(ServiceProvider(name="city auto care"))

        # Search & update provider.
        found = self.providers.search("555-0101")
        self.assertEqual(len(found), 1)
        self.provider.phone = "555-9999"
        self.assertEqual(self.providers.update(self.provider).phone, "555-9999")

    def test_schedule_crud_and_filtering(self) -> None:
        s1 = self.schedules.create(
            MaintenanceSchedule(
                vehicle_id=self.v1.vehicle_id,
                category_id=self.oil_cat.category_id,
                provider_id=self.provider.provider_id,
                title="45,000 km Oil Change",
                due_date="2027-02-01",
                due_odometer=45000,
                recurrence_interval_days=180,
                recurrence_interval_km=5000,
            )
        )
        self.schedules.create(
            MaintenanceSchedule(
                vehicle_id=self.v2.vehicle_id,
                category_id=self.tire_cat.category_id,
                title="Tire Rotation",
                due_odometer=90000,
            )
        )

        # Joined fields populated cleanly.
        self.assertEqual(s1.plate_number, "ABC-101")
        self.assertEqual(s1.category_name, "Oil Change")
        self.assertEqual(s1.provider_name, "City Auto Care")

        # Must specify due_date or due_odometer.
        with self.assertRaises(ValidationError):
            self.schedules.create(
                MaintenanceSchedule(
                    vehicle_id=self.v1.vehicle_id,
                    category_id=self.brake_cat.category_id,
                    title="Invalid no trigger",
                )
            )

        # Filter by vehicle and keyword.
        self.assertEqual(len(self.schedules.get_upcoming(self.v1.vehicle_id)), 1)
        self.assertEqual(len(self.schedules.filter_schedules(keyword="rotation")), 1)

        # Update status and delete.
        self.schedules.update_status(s1.schedule_id, "Cancelled")
        self.assertEqual(self.schedules.get_by_id(s1.schedule_id).schedule_status, "Cancelled")
        self.schedules.delete(s1.schedule_id)
        with self.assertRaises(NotFoundError):
            self.schedules.get_by_id(s1.schedule_id)

    def test_records_history_expenses_filtering_and_fk_policies(self) -> None:
        sched = self.schedules.create(
            MaintenanceSchedule(
                vehicle_id=self.v1.vehicle_id,
                category_id=self.oil_cat.category_id,
                title="Scheduled Oil Change",
                due_date="2026-12-15",
                due_odometer=40000,
            )
        )

        r1 = self.records.create(
            MaintenanceRecord(
                vehicle_id=self.v1.vehicle_id,
                category_id=self.oil_cat.category_id,
                provider_id=self.provider.provider_id,
                schedule_id=sched.schedule_id,
                service_date="2026-10-01",
                odometer_at_service=38000,
                cost=80.00,
                description="Full synthetic oil and filter",
                invoice_ref="INV-1001",
            )
        )
        r2 = self.records.create(
            MaintenanceRecord(
                vehicle_id=self.v1.vehicle_id,
                category_id=self.brake_cat.category_id,
                service_date="2026-11-15",
                odometer_at_service=39800,
                cost=220.50,
                description="Front brake pads replaced",
                invoice_ref="INV-1002",
            )
        )
        self.records.create(
            MaintenanceRecord(
                vehicle_id=self.v2.vehicle_id,
                category_id=self.oil_cat.category_id,
                service_date="2026-11-20",
                odometer_at_service=84000,
                cost=120.00,
                description="Diesel oil service",
            )
        )

        # Unique schedule_id prevents fulfilling the same schedule twice.
        with self.assertRaises(DuplicateRecordError):
            self.records.create(
                MaintenanceRecord(
                    vehicle_id=self.v1.vehicle_id,
                    category_id=self.oil_cat.category_id,
                    schedule_id=sched.schedule_id,
                    service_date="2026-11-25",
                    odometer_at_service=40000,
                    cost=50.00,
                    description="Duplicate schedule fulfillment",
                )
            )

        # Deleting a vehicle with service history is blocked (ON DELETE RESTRICT).
        with self.assertRaises(ConstraintError):
            self.vehicles.delete(self.v1.vehicle_id)

        # Deleting a category in use is blocked (ON DELETE RESTRICT).
        with self.assertRaises(ConstraintError):
            self.categories.delete(self.oil_cat.category_id)

        # Deleting a provider preserves service history with NULL provider_id (ON DELETE SET NULL).
        self.providers.delete(self.provider.provider_id)
        self.assertIsNone(self.records.get_by_id(r1.record_id).provider_id)

        # Service History order & summary strip.
        history = self.records.get_vehicle_history(self.v1.vehicle_id, newest_first=True)
        self.assertEqual([r.record_id for r in history], [r2.record_id, r1.record_id])
        v1_summary = self.records.get_vehicle_history_summary(self.v1.vehicle_id)
        self.assertEqual(v1_summary["total_services"], 2)
        self.assertEqual(v1_summary["total_cost"], 300.50)
        self.assertEqual(v1_summary["last_service_date"], "2026-11-15")
        self.assertEqual(v1_summary["unique_categories"], ["Brake Service", "Oil Change"])

        # Search & Multi-criteria filtering.
        self.assertEqual(len(self.records.filter_records(keyword="INV-1002")), 1)
        self.assertEqual(
            len(self.records.filter_records(start_date="2026-11-01", end_date="2026-11-30")),
            2,
        )
        self.assertEqual(len(self.records.filter_records(min_cost=100, max_cost=200)), 1)
        self.assertEqual(len(self.records.filter_records(category_id=self.oil_cat.category_id)), 2)

        # Expense Tracking aggregations.
        summary = self.records.get_expense_summary()
        self.assertEqual(summary["service_count"], 3)
        self.assertEqual(summary["total_cost"], 420.50)
        self.assertEqual(summary["min_cost"], 80.00)
        self.assertEqual(summary["max_cost"], 220.50)

        by_cat = self.records.get_expenses_by_category()
        self.assertEqual(by_cat["Brake Service"], 220.50)
        self.assertEqual(by_cat["Oil Change"], 200.00)

        by_vehicle = self.records.get_expenses_by_vehicle()
        self.assertEqual(by_vehicle[0]["total_cost"], 300.50)
        self.assertEqual(by_vehicle[1]["total_cost"], 120.00)

        by_month = self.records.get_expenses_by_month()
        self.assertEqual(by_month["2026-10"], 80.00)
        self.assertEqual(by_month["2026-11"], 340.50)

        # Duplicate detection helper works.
        self.assertIsNotNone(
            self.records.find_potential_duplicate(
                self.v1.vehicle_id, self.oil_cat.category_id, "2026-10-01", 38000, 80.00
            )
        )

        # Update & delete record.
        r2.cost = 240.00
        updated_r2 = self.records.update(r2)
        self.assertEqual(updated_r2.cost, 240.00)
        self.records.delete(r1.record_id)
        self.assertEqual(self.records.get_expense_summary(self.v1.vehicle_id)["total_cost"], 240.00)


if __name__ == "__main__":
    unittest.main()
