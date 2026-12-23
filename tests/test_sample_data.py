"""Tests verifying fictional sample seeding, idempotency, user-data protection, and reset."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from database.category_repository import CategoryRepository
from database.connection import DEFAULT_SERVICE_CATEGORIES, DatabaseManager
from database.provider_repository import ProviderRepository
from database.record_repository import MaintenanceRecordRepository
from database.schedule_repository import ScheduleRepository
from database.seed_data import SAMPLE_MARKER, SampleDataSeeder
from database.vehicle_repository import VehicleRepository
from gui.app import VehicleMaintenanceApp
from services.lookup_service import LookupService
from services.maintenance_service import MaintenanceService
from services.report_service import ReportService
from services.sample_data_service import SampleDataService
from services.schedule_service import ScheduleService
from services.settings_service import SettingsService
from services.vehicle_service import VehicleService
from utils.exceptions import ConstraintError


class TestSampleDataSeeding(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.db_manager = DatabaseManager(self.root / "sample_test.db")
        self.db_manager.initialize_database()

        self.vr = VehicleRepository(self.db_manager)
        self.cr = CategoryRepository(self.db_manager)
        self.pr = ProviderRepository(self.db_manager)
        self.sr = ScheduleRepository(self.db_manager)
        self.rr = MaintenanceRecordRepository(self.db_manager)

        self.settings = SettingsService(settings_path=self.root / "settings.json")
        self.seeder = SampleDataSeeder(self.db_manager)
        self.sample_service = SampleDataService(self.seeder, self.settings)
        self.lookup = LookupService(self.cr, self.pr)
        self.vs = VehicleService(self.vr)
        self.ss = ScheduleService(self.sr, self.vr)
        self.ms = MaintenanceService(self.db_manager, self.rr, self.vr, self.sr)
        self.rs = ReportService(self.vr, self.rr, self.ss)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_auto_seed_once_no_duplicates_and_respects_clear(self) -> None:
        first = self.sample_service.auto_seed_on_first_run()
        self.assertTrue(first["seeded"])
        self.assertEqual(first["vehicles_added"], 10)
        self.assertEqual(first["providers_added"], 6)
        self.assertEqual(first["schedules_added"], 16)
        self.assertEqual(first["records_added"], 24)
        self.assertTrue(self.settings.get("sample_data_seeded"))

        # Second startup must NOT insert duplicates.
        second = self.sample_service.auto_seed_on_first_run()
        self.assertFalse(second["seeded"])
        self.assertEqual(len(self.vs.list_vehicles()), 10)
        self.assertEqual(len(self.ms.list_records()), 24)

        # Explicit additive load again must also insert 0 duplicates.
        repeat = self.sample_service.load_sample_data()
        self.assertFalse(repeat["seeded"])
        self.assertEqual(repeat["vehicles_added"], 0)
        self.assertEqual(repeat["records_added"], 0)

        # Even if user deletes all rows later, auto_seed must NOT re-insert them.
        with self.db_manager.transaction() as conn:
            conn.execute("DELETE FROM maintenance_records")
            conn.execute("DELETE FROM maintenance_schedules")
            conn.execute("DELETE FROM service_providers")
            conn.execute("DELETE FROM vehicles")
        third = self.sample_service.auto_seed_on_first_run()
        self.assertFalse(third["seeded"])
        self.assertEqual(len(self.vs.list_vehicles()), 0)

    def test_existing_user_data_never_overwritten(self) -> None:
        real = self.vs.add_vehicle("REAL-001", "Mazda", "CX-5", 2024, "Gasoline", 5000)

        # Auto-seed sees existing user record and skips without modifying it.
        skipped = self.sample_service.auto_seed_on_first_run()
        self.assertFalse(skipped["seeded"])
        self.assertTrue(self.settings.get("sample_data_seeded"))
        self.assertEqual(len(self.vs.list_vehicles()), 1)

        # Explicit Load Sample Data adds demo rows alongside real user data safely.
        added = self.sample_service.load_sample_data()
        self.assertTrue(added["seeded"])
        plates = {v.plate_number for v in self.vs.list_vehicles()}
        self.assertIn("REAL-001", plates)
        self.assertIn("DEMO-101", plates)
        self.assertEqual(self.vs.get_vehicle(real.vehicle_id).make, "Mazda")

    def test_sample_markers_stats_timelines_and_delete_rules(self) -> None:
        self.sample_service.auto_seed_on_first_run()

        vehicles = self.vs.list_vehicles()
        for v in vehicles:
            self.assertTrue(v.plate_number.startswith("DEMO-"))
            self.assertIn(SAMPLE_MARKER, v.notes or "")

        for p in self.lookup.list_providers():
            self.assertIn("(Sample)", p.name)
            self.assertIn(SAMPLE_MARKER, p.notes or "")

        for r in self.ms.list_records():
            self.assertTrue((r.invoice_ref or "").startswith("SMP-"))
            self.assertIn(SAMPLE_MARKER, r.notes or "")

        # Verify every vehicle's sample service odometer history is strictly non-decreasing.
        for v in vehicles:
            history = self.ms.get_vehicle_history(v.vehicle_id, newest_first=False)
            prev_odo = -1
            for entry in history:
                self.assertGreaterEqual(entry.odometer_at_service, prev_odo)
                prev_odo = entry.odometer_at_service
            self.assertLessEqual(prev_odo, v.current_odometer)

        # Dashboard & Reports reflect real computed SQLite stats.
        dash = self.rs.get_dashboard_summary(self.settings.get_all())
        self.assertEqual(dash["total_vehicles"], 10)
        self.assertEqual(dash["active_vehicles"], 8)
        self.assertEqual(dash["total_services"], 24)
        self.assertEqual(dash["overdue_count"], 4)
        self.assertEqual(dash["due_soon_count"], 4)
        self.assertAlmostEqual(dash["total_expenses"], 3793.05, places=2)

        exp_report = self.rs.generate_expense_report()
        self.assertEqual(exp_report["summary"]["service_count"], 24)
        self.assertAlmostEqual(exp_report["summary"]["total_cost"], 3793.05, places=2)

        # DEMO-101 has service history -> deletion blocked by ON DELETE RESTRICT.
        demo_101 = self.vr.get_by_plate("DEMO-101")
        with self.assertRaises(ConstraintError):
            self.vs.delete_vehicle(demo_101.vehicle_id)

        # DEMO-505 has no service history -> deletion succeeds cleanly (cascade schedule).
        demo_505 = self.vr.get_by_plate("DEMO-505")
        self.vs.delete_vehicle(demo_505.vehicle_id)
        self.assertEqual(len(self.vs.list_vehicles()), 9)

        # Reset restores all 10 sample vehicles and keeps the 10 built-in categories.
        self.lookup.add_category("Temp Custom Category")
        self.sample_service.reset_to_sample_data()
        self.assertEqual(len(self.vs.list_vehicles()), 10)
        self.assertEqual(len(self.ms.list_records()), 24)
        self.assertEqual(len(self.lookup.list_categories()), len(DEFAULT_SERVICE_CATEGORIES))

    def test_settings_gui_sample_buttons(self) -> None:
        app = VehicleMaintenanceApp(
            self.settings,
            self.lookup,
            self.vs,
            self.ss,
            self.ms,
            self.rs,
            sample_data_service=self.sample_service,
        )
        app.withdraw()
        try:
            with (
                patch("gui.components.dialogs.messagebox.showinfo") as mock_info,
                patch("gui.components.dialogs.messagebox.askyesno", return_value=True),
            ):
                app.show_view("settings")
                s_view = app._views["settings"]
                s_view._load_sample_data()
                self.assertTrue(mock_info.called)
                self.assertEqual(len(self.vs.list_vehicles()), 10)

                # Reset after adding a user vehicle wipes it cleanly back to 10 sample vehicles.
                self.vs.add_vehicle("USR-999", "Volvo", "XC60", 2023, "Hybrid", 1000)
                self.assertEqual(len(self.vs.list_vehicles()), 11)
                s_view._reset_sample_data()
                self.assertEqual(len(self.vs.list_vehicles()), 10)

                app.show_view("dashboard")
                self.assertEqual(app._views["dashboard"].card_vehicles._value_label.cget("text"), "10")
                self.assertEqual(app._views["dashboard"].card_services._value_label.cget("text"), "24")
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
