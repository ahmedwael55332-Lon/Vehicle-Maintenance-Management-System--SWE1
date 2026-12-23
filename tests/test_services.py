"""Integration tests for business logic services, transactions, sets, while loops, and exports."""

from datetime import date
from pathlib import Path
import tempfile
import unittest

from database.category_repository import CategoryRepository
from database.connection import DatabaseManager
from database.provider_repository import ProviderRepository
from database.record_repository import MaintenanceRecordRepository
from database.schedule_repository import ScheduleRepository
from database.vehicle_repository import VehicleRepository
from services.lookup_service import LookupService
from services.maintenance_service import MaintenanceService
from services.report_service import ReportService
from services.schedule_service import ScheduleService
from services.settings_service import SettingsService
from services.vehicle_service import VehicleService
from utils.exceptions import DuplicateRecordError, ValidationError
from utils.file_manager import read_text_file


class TestServices(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.db_manager = DatabaseManager(root / "services.db")
        self.db_manager.initialize_database()

        self.vehicle_repo = VehicleRepository(self.db_manager)
        self.category_repo = CategoryRepository(self.db_manager)
        self.provider_repo = ProviderRepository(self.db_manager)
        self.schedule_repo = ScheduleRepository(self.db_manager)
        self.record_repo = MaintenanceRecordRepository(self.db_manager)

        self.settings_service = SettingsService(settings_path=root / "settings.json")
        self.lookup_service = LookupService(self.category_repo, self.provider_repo)
        self.vehicle_service = VehicleService(self.vehicle_repo)
        self.schedule_service = ScheduleService(self.schedule_repo, self.vehicle_repo)
        self.maintenance_service = MaintenanceService(
            self.db_manager, self.record_repo, self.vehicle_repo, self.schedule_repo
        )
        self.report_service = ReportService(
            self.vehicle_repo, self.record_repo, self.schedule_service
        )

        self.v1 = self.vehicle_service.add_vehicle(
            plate_number="abc-100",
            make="Toyota",
            model="Camry",
            year=2021,
            fuel_type="Hybrid",
            current_odometer=30000,
        )
        self.v2 = self.vehicle_service.add_vehicle(
            plate_number="abc-200",
            make="Honda",
            model="Accord",
            year=2020,
            fuel_type="Gasoline",
            current_odometer=50000,
        )
        self.oil = self.category_repo.get_by_name("Oil Change")
        self.brakes = self.category_repo.get_by_name("Brake Service")
        self.tires = self.category_repo.get_by_name("Tire Service")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_settings_validation_and_persistence(self) -> None:
        updated = self.settings_service.update({"currency_symbol": "EUR ", "due_soon_days": 21})
        self.assertEqual(updated["currency_symbol"], "EUR")
        self.assertEqual(updated["due_soon_days"], 21)

        with self.assertRaises(ValidationError):
            self.settings_service.update({"due_soon_km": 0})

    def test_vehicle_grouping_and_quick_odometer(self) -> None:
        grouped = self.vehicle_service.group_vehicles_by_prefix()
        self.assertIn("ABC", grouped)
        self.assertEqual(len(grouped["ABC"]), 2)

        updated = self.vehicle_service.quick_update_odometer(self.v1.vehicle_id, 31500)
        self.assertEqual(updated.current_odometer, 31500)

        with self.assertRaises(ValidationError):
            self.vehicle_service.quick_update_odometer(self.v1.vehicle_id, 29000)

    def test_urgency_evaluation_and_while_loop_projection(self) -> None:
        overdue = self.schedule_service.create_schedule(
            self.v1.vehicle_id,
            self.oil.category_id,
            "Overdue Oil",
            due_date="2026-12-01",
            due_odometer=29500,
            recurrence_interval_days=180,
            recurrence_interval_km=5000,
        )
        due_soon = self.schedule_service.create_schedule(
            self.v1.vehicle_id,
            self.brakes.category_id,
            "Upcoming Brakes",
            due_date="2026-12-30",
        )
        up_to_date = self.schedule_service.create_schedule(
            self.v1.vehicle_id,
            self.tires.category_id,
            "Future Tires",
            due_date="2027-06-01",
            due_odometer=45000,
        )

        ref = date(2026, 12, 23)
        self.assertEqual(
            self.schedule_service.evaluate_urgency(overdue, 14, 500, ref), "Overdue"
        )
        self.assertEqual(
            self.schedule_service.evaluate_urgency(due_soon, 14, 500, ref), "Due Soon"
        )
        self.assertEqual(
            self.schedule_service.evaluate_urgency(up_to_date, 14, 500, ref), "Up to Date"
        )

        listed = self.schedule_service.list_schedules(
            vehicle_id=self.v1.vehicle_id,
            due_soon_days=14,
            due_soon_km=500,
            reference_date=ref,
        )
        self.assertEqual(
            [s.urgency_status for s in listed], ["Overdue", "Due Soon", "Up to Date"]
        )

        milestones = self.schedule_service.project_recurring_milestones(overdue, max_occurrences=3)
        self.assertEqual(len(milestones), 3)
        self.assertEqual(milestones[0], (1, "2027-05-30", 34500))
        self.assertEqual(milestones[2][2], 44500)

    def test_atomic_log_maintenance_renewal_and_guards(self) -> None:
        sched = self.schedule_service.create_schedule(
            self.v1.vehicle_id,
            self.oil.category_id,
            "Oil Change",
            due_date="2026-12-20",
            due_odometer=30000,
            recurrence_interval_days=180,
            recurrence_interval_km=5000,
        )

        prefill = self.maintenance_service.prepare_form_from_schedule(sched.schedule_id)
        self.assertEqual(prefill["description"], "Oil Change")

        result = self.maintenance_service.log_maintenance(
            vehicle_id=self.v1.vehicle_id,
            category_id=self.oil.category_id,
            service_date="2026-12-20",
            odometer_at_service=31200,
            cost=85.50,
            description="Oil and filter replacement",
            schedule_id=sched.schedule_id,
            auto_renew_schedule=True,
        )
        self.assertTrue(result["odometer_updated"])
        self.assertIsNotNone(result["renewed_schedule"])
        self.assertEqual(self.vehicle_service.get_vehicle(self.v1.vehicle_id).current_odometer, 31200)
        self.assertEqual(self.schedule_service.get_schedule(sched.schedule_id).schedule_status, "Completed")
        self.assertEqual(result["renewed_schedule"].due_odometer, 36200)
        self.assertEqual(result["renewed_schedule"].due_date, "2027-06-18")

        # Completed schedule cannot be edited or cancelled.
        with self.assertRaises(ValidationError):
            self.schedule_service.cancel_schedule(sched.schedule_id)

        # Duplicate record guard raises DuplicateRecordError.
        with self.assertRaises(DuplicateRecordError):
            self.maintenance_service.log_maintenance(
                vehicle_id=self.v1.vehicle_id,
                category_id=self.oil.category_id,
                service_date="2026-12-20",
                odometer_at_service=31200,
                cost=85.50,
                description="Accidental double submit",
            )

        # Earlier service date with higher odometer contradicts timeline.
        with self.assertRaises(ValidationError):
            self.maintenance_service.log_maintenance(
                vehicle_id=self.v1.vehicle_id,
                category_id=self.brakes.category_id,
                service_date="2026-11-01",
                odometer_at_service=32000,
                cost=120.00,
                description="Contradictory mileage",
            )

    def test_dashboard_category_sets_reports_and_exports(self) -> None:
        self.schedule_service.create_schedule(
            self.v1.vehicle_id,
            self.brakes.category_id,
            "Brake Check",
            due_date="2026-12-10",
        )
        self.maintenance_service.log_maintenance(
            vehicle_id=self.v1.vehicle_id,
            category_id=self.oil.category_id,
            service_date="2026-12-05",
            odometer_at_service=30500,
            cost=90.00,
            description="Routine oil change service with synthetic oil and filter",
        )

        coverage = self.report_service.get_category_coverage(self.v1.vehicle_id)
        self.assertEqual(coverage["scheduled"], {"Brake Service"})
        self.assertEqual(coverage["completed"], {"Oil Change"})
        self.assertEqual(coverage["scheduled_not_yet_completed"], {"Brake Service"})

        settings = self.settings_service.get_all()
        dashboard = self.report_service.get_dashboard_summary(settings)
        self.assertEqual(dashboard["total_vehicles"], 2)
        self.assertEqual(dashboard["total_services"], 1)
        self.assertEqual(dashboard["total_expenses"], 90.00)
        self.assertEqual(dashboard["overdue_count"], 1)

        maint_report = self.report_service.generate_maintenance_report(settings=settings)
        exp_report = self.report_service.generate_expense_report()

        export_dir = Path(self.temp_dir.name) / "exports"
        csv_path_1 = self.report_service.export_report_to_csv(
            exp_report, export_dir / "expenses.csv", overwrite=False
        )
        # Second export with overwrite=False exercises the while-loop collision resolver.
        csv_path_2 = self.report_service.export_report_to_csv(
            exp_report, export_dir / "expenses.csv", overwrite=False
        )
        self.assertTrue(csv_path_1.exists())
        self.assertTrue(csv_path_2.exists())
        self.assertNotEqual(csv_path_1, csv_path_2)
        self.assertIn("expenses_1.csv", csv_path_2.name)

        txt_path = self.report_service.export_report_to_txt(
            maint_report, export_dir / "summary.txt", settings
        )
        content = read_text_file(txt_path)
        self.assertIn("MAINTENANCE SUMMARY REPORT", content)
        self.assertIn("Oil Change", content)


if __name__ == "__main__":
    unittest.main()
