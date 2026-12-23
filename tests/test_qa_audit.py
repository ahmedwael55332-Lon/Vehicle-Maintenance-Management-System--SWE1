"""Comprehensive QA audit tests covering edge cases, regression fixes, OOP boundaries, and GUI buttons."""

import ast
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import customtkinter as ctk

from database.category_repository import CategoryRepository
from database.connection import DatabaseManager
from database.provider_repository import ProviderRepository
from database.record_repository import MaintenanceRecordRepository
from database.schedule_repository import ScheduleRepository
from database.vehicle_repository import VehicleRepository
from gui.app import NAV_ITEMS, VehicleMaintenanceApp
from services.lookup_service import LookupService
from services.maintenance_service import MaintenanceService
from services.report_service import ReportService
from services.schedule_service import ScheduleService
from services.settings_service import SettingsService
from services.vehicle_service import VehicleService
from utils.date_helpers import parse_iso_date
from utils.exceptions import (
    DatabaseError,
    DuplicateRecordError,
    FileOperationError,
    NotFoundError,
    ValidationError,
)
from utils.file_manager import export_text_report, read_text_file
from utils.validators import validate_cost, validate_non_negative_int, validate_plate_number

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _iter_ctk_buttons(widget) -> list[ctk.CTkButton]:
    """Recursively collect every CTkButton inside a widget tree."""
    buttons: list[ctk.CTkButton] = []
    for child in widget.winfo_children():
        if isinstance(child, ctk.CTkButton):
            buttons.append(child)
        buttons.extend(_iter_ctk_buttons(child))
    return buttons


class TestQaAudit(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.db_manager = DatabaseManager(self.root / "qa.db")
        self.db_manager.initialize_database()

        self.vr = VehicleRepository(self.db_manager)
        self.cr = CategoryRepository(self.db_manager)
        self.pr = ProviderRepository(self.db_manager)
        self.sr = ScheduleRepository(self.db_manager)
        self.rr = MaintenanceRecordRepository(self.db_manager)

        self.settings = SettingsService(settings_path=self.root / "settings.json")
        self.lookup = LookupService(self.cr, self.pr)
        self.vs = VehicleService(self.vr)
        self.ss = ScheduleService(self.sr, self.vr)
        self.ms = MaintenanceService(self.db_manager, self.rr, self.vr, self.sr)
        self.rs = ReportService(self.vr, self.rr, self.ss)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_validation_regression_fixes(self) -> None:
        # Fixed bugs: nan, inf, punctuation-only plate, bool masquerading as int.
        for bad_cost in ("nan", "inf", "-inf", True, False):
            with self.assertRaises(ValidationError):
                validate_cost(bad_cost)
        with self.assertRaises(ValidationError):
            validate_plate_number("---")
        with self.assertRaises(ValidationError):
            validate_non_negative_int(True, "Odometer")

        # Leap year check.
        self.assertEqual(parse_iso_date("2024-02-29").day, 29)
        with self.assertRaises(ValueError):
            parse_iso_date("2026-02-29")

    def test_corrupt_and_invalid_settings_recovery(self) -> None:
        bad_json_path = self.root / "corrupt.json"
        bad_json_path.write_text("{not valid json", encoding="utf-8")
        recovered = SettingsService(settings_path=bad_json_path)
        self.assertEqual(recovered.get("due_soon_days"), 14)

        bad_types_path = self.root / "bad_types.json"
        bad_types_path.write_text('{"due_soon_days": "abc", "due_soon_km": -50}', encoding="utf-8")
        recovered_types = SettingsService(settings_path=bad_types_path)
        self.assertEqual(recovered_types.get("due_soon_days"), 14)
        self.assertEqual(recovered_types.get("due_soon_km"), 500)

    def test_database_transaction_rollback_and_invalid_path(self) -> None:
        v = self.vs.add_vehicle("RBK-001", "Kia", "Rio", 2020, "Gasoline", 10000)
        cat = self.cr.get_by_name("Oil Change")

        # Mid-transaction error must roll back the odometer update completely.
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db_manager.transaction() as conn:
                self.vr.update_odometer(v.vehicle_id, 99999, conn=conn)
                conn.execute(
                    """
                    INSERT INTO maintenance_records
                        (vehicle_id, category_id, service_date, odometer_at_service, cost, description)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (v.vehicle_id, cat.category_id, "2026-12-01", 12000, -10.0, "Triggers rollback"),
                )
        self.assertEqual(self.vs.get_vehicle(v.vehicle_id).current_odometer, 10000)

        # Using a directory path as DB file must raise DatabaseError cleanly.
        dir_db = DatabaseManager(self.root)
        with self.assertRaises(DatabaseError):
            dir_db.initialize_database()

    def test_file_export_error_and_empty_reports(self) -> None:
        # Exporting to an existing directory path must raise FileOperationError.
        with self.assertRaises(FileOperationError):
            export_text_report(self.root, "hello")

        # Reading a nonexistent file must raise FileOperationError.
        with self.assertRaises(FileOperationError):
            read_text_file(self.root / "missing_file.txt")

        # Empty Maintenance & Expense reports render cleanly without errors.
        cfg = self.settings.get_all()
        m_rep = self.rs.generate_maintenance_report(settings=cfg)
        e_rep = self.rs.generate_expense_report()
        self.assertIn("No completed services", self.rs.format_report_as_text(m_rep, cfg))
        self.assertIn("No expenses match", self.rs.format_report_as_text(e_rep, cfg))

    def test_schedule_reactivation_and_zero_cost_warranty(self) -> None:
        v = self.vs.add_vehicle("WAR-001", "Subaru", "Impreza", 2023, "Gasoline", 12000)
        cat = self.cr.get_by_name("Battery")
        sched = self.ss.create_schedule(v.vehicle_id, cat.category_id, "Battery Check", due_date="2027-01-10")
        self.ss.cancel_schedule(sched.schedule_id)
        self.assertEqual(self.ss.get_schedule(sched.schedule_id).schedule_status, "Cancelled")

        reactivated = self.ss.update_schedule(
            sched.schedule_id,
            v.vehicle_id,
            cat.category_id,
            "Battery Check",
            due_date="2027-01-20",
            schedule_status="Pending",
        )
        self.assertEqual(reactivated.schedule_status, "Pending")

        # Free warranty service (cost = 0.0) is accepted and tracked cleanly.
        self.ms.log_maintenance(
            v.vehicle_id, cat.category_id, "2026-12-10", 12000, 0.0, "Warranty battery replacement"
        )
        overview = self.rs.get_expense_overview(v.vehicle_id)
        self.assertEqual(overview["summary"]["service_count"], 1)
        self.assertEqual(overview["summary"]["total_cost"], 0.0)

        # Updating missing ID raises NotFoundError.
        with self.assertRaises(NotFoundError):
            self.vs.get_vehicle(999999)

        # Duplicate plate on vehicle update raises DuplicateRecordError.
        v2 = self.vs.add_vehicle("WAR-002", "Honda", "Fit", 2022, "Gasoline", 8000)
        with self.assertRaises(DuplicateRecordError):
            self.vs.update_vehicle(
                v2.vehicle_id, "war-001", "Honda", "Fit", 2022, "Gasoline", 8000, "Active"
            )

    def test_oop_layer_isolation_in_gui(self) -> None:
        # GUI layer must never import sqlite3 or database repositories directly.
        gui_files = list((PROJECT_ROOT / "gui").rglob("*.py"))
        self.assertGreater(len(gui_files), 8)
        for py_file in gui_files:
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotEqual(alias.name, "sqlite3", f"{py_file} imports sqlite3")
                        self.assertFalse(
                            alias.name.startswith("database"), f"{py_file} imports database layer"
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotEqual(node.module, "sqlite3", f"{py_file} imports sqlite3")
                    self.assertFalse(
                        node.module.startswith("database"), f"{py_file} imports database layer"
                    )

    def test_all_gui_buttons_wired_and_report_auto_sync(self) -> None:
        app = VehicleMaintenanceApp(
            self.settings, self.lookup, self.vs, self.ss, self.ms, self.rs
        )
        app.withdraw()
        try:
            # Verify every single CTkButton in the entire window has an active command callback.
            buttons = _iter_ctk_buttons(app)
            self.assertGreater(len(buttons), 25)
            for btn in buttons:
                self.assertIsNotNone(btn._command, f"Button '{btn.cget('text')}' has no command!")
                self.assertTrue(callable(btn._command), f"Button '{btn.cget('text')}' command not callable!")

            # Verify navigation across all views + Report type switch auto-sync.
            for key, _label in NAV_ITEMS:
                app.show_view(key)
                app.update_idletasks()

            r_view = app._views["reports"]
            r_view.generate_report()
            self.assertEqual(r_view._current_report["report_type"], "Maintenance Summary Report")
            r_view.report_type_menu.set("Expense Summary Report")
            r_view._on_report_option_change()
            self.assertEqual(r_view._current_report["report_type"], "Expense Summary Report")

            # Verify unexpected callback exception handler logs cleanly without raising.
            with patch("gui.components.dialogs.messagebox.showerror") as mock_err:
                app._handle_callback_exception(RuntimeError, RuntimeError("Simulated bug"), None)
                self.assertTrue(mock_err.called)
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
