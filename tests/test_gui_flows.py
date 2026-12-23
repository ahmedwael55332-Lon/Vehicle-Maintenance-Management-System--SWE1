"""End-to-end integration tests exercising real GUI views, dialogs, validation, and live SQLite."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from database.category_repository import CategoryRepository
from database.connection import DatabaseManager
from database.provider_repository import ProviderRepository
from database.record_repository import MaintenanceRecordRepository
from database.schedule_repository import ScheduleRepository
from database.vehicle_repository import VehicleRepository
from gui.app import VehicleMaintenanceApp
from gui.views.maintenance_view import MaintenanceFormDialog
from gui.views.schedules_view import ScheduleFormDialog
from gui.views.settings_view import CategoryFormDialog, ProviderFormDialog
from gui.views.vehicles_view import VehicleFormDialog
from services.lookup_service import LookupService
from services.maintenance_service import MaintenanceService
from services.report_service import ReportService
from services.schedule_service import ScheduleService
from services.settings_service import SettingsService
from services.vehicle_service import VehicleService


class TestGuiEndToEndFlows(unittest.TestCase):
    """Drives real GUI forms/buttons against an isolated SQLite database."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        db = DatabaseManager(self.root / "gui_e2e.db")
        db.initialize_database()

        self.vehicle_repo = VehicleRepository(db)
        self.category_repo = CategoryRepository(db)
        self.provider_repo = ProviderRepository(db)
        self.schedule_repo = ScheduleRepository(db)
        self.record_repo = MaintenanceRecordRepository(db)

        self.settings_service = SettingsService(settings_path=self.root / "settings.json")
        self.lookup_service = LookupService(self.category_repo, self.provider_repo)
        self.vehicle_service = VehicleService(self.vehicle_repo)
        self.schedule_service = ScheduleService(self.schedule_repo, self.vehicle_repo)
        self.maintenance_service = MaintenanceService(
            db, self.record_repo, self.vehicle_repo, self.schedule_repo
        )
        self.report_service = ReportService(
            self.vehicle_repo, self.record_repo, self.schedule_service
        )

        self.app = VehicleMaintenanceApp(
            settings_service=self.settings_service,
            lookup_service=self.lookup_service,
            vehicle_service=self.vehicle_service,
            schedule_service=self.schedule_service,
            maintenance_service=self.maintenance_service,
            report_service=self.report_service,
        )
        self.app.withdraw()

    def tearDown(self) -> None:
        try:
            self.app.destroy()
        except Exception:
            pass
        self.temp_dir.cleanup()

    def test_complete_end_to_end_gui_workflows(self) -> None:
        with (
            patch("gui.components.dialogs.messagebox.showinfo") as mock_info,
            patch("gui.components.dialogs.messagebox.showerror") as mock_error,
            patch("gui.components.dialogs.messagebox.showwarning") as mock_warn,
            patch("gui.components.dialogs.messagebox.askyesno", return_value=True),
        ):
            # 1. Empty dashboard starts strictly at zero (no hardcoded data).
            dash = self.app._views["dashboard"]
            self.assertEqual(dash.card_vehicles._value_label.cget("text"), "0")
            self.assertEqual(dash.card_services._value_label.cget("text"), "0")
            self.assertEqual(dash.card_expenses._value_label.cget("text"), "$0.00")

            # 2. Invalid input in Add Vehicle form raises friendly error dialog.
            self.app.show_view("vehicles")
            v_view = self.app._views["vehicles"]
            bad_dialog = VehicleFormDialog(v_view, self.app)
            bad_dialog.plate_entry.insert(0, "   ")
            bad_dialog.make_entry.insert(0, "Toyota")
            bad_dialog.model_entry.insert(0, "Corolla")
            bad_dialog.year_entry.insert(0, "2022")
            bad_dialog._save()
            self.assertTrue(mock_error.called)
            bad_dialog.destroy()
            mock_error.reset_mock()

            # 3. Valid Add Vehicle saves to SQLite and refreshes table.
            add_v = VehicleFormDialog(v_view, self.app)
            add_v.plate_entry.insert(0, " ksa - 777 ")
            add_v.make_entry.insert(0, "Toyota")
            add_v.model_entry.insert(0, "Camry")
            add_v.year_entry.insert(0, "2023")
            add_v.odometer_entry.delete(0, "end")
            add_v.odometer_entry.insert(0, "20000")
            add_v._save()
            self.assertTrue(mock_info.called)
            vehicles = self.vehicle_service.list_vehicles()
            self.assertEqual(len(vehicles), 1)
            self.assertEqual(vehicles[0].plate_number, "KSA-777")
            self.assertEqual(len(v_view.table.tree.get_children()), 1)

            # 4. Search & Reset on Vehicles view.
            v_view.search_bar.entry.insert(0, "nonexistent")
            v_view.refresh()
            self.assertEqual(len(v_view.table.tree.get_children()), 0)
            v_view.search_bar._trigger_clear()
            self.assertEqual(len(v_view.table.tree.get_children()), 1)

            # 5. Add Custom Category & Provider through Settings modal forms.
            self.app.show_view("settings")
            s_view = self.app._views["settings"]
            cat_dlg = CategoryFormDialog(s_view, self.app)
            cat_dlg.name_entry.insert(0, "Suspension")
            cat_dlg._save()
            prov_dlg = ProviderFormDialog(s_view, self.app)
            prov_dlg.name_entry.insert(0, "Apex Garage")
            prov_dlg.phone_entry.insert(0, "555-2222")
            prov_dlg._save()
            self.assertEqual(len(self.lookup_service.list_providers()), 1)

            # 6. Schedule recurring maintenance (already overdue to test badge & alerts).
            self.app.show_view("schedules")
            sc_view = self.app._views["schedules"]
            sc_dlg = ScheduleFormDialog(sc_view, self.app)
            sc_dlg.title_entry.insert(0, "Overdue Oil Change")
            sc_dlg.due_date_entry.insert(0, "2026-12-01")
            sc_dlg.due_odo_entry.insert(0, "19000")
            sc_dlg.interval_days_entry.insert(0, "180")
            sc_dlg.interval_km_entry.insert(0, "5000")
            sc_dlg._save()
            self.assertIn("overdue", self.app._overdue_badge.cget("text").lower())

            # 7. Fulfill schedule via MaintenanceFormDialog (auto-bumps odometer & renews schedule).
            sched = self.schedule_service.list_schedules()[0]
            prefill = self.maintenance_service.prepare_form_from_schedule(sched.schedule_id)
            self.app.show_view("maintenance")
            m_view = self.app._views["maintenance"]
            m_dlg = MaintenanceFormDialog(m_view, self.app, prefill=prefill)
            m_dlg.odometer_entry.delete(0, "end")
            m_dlg.odometer_entry.insert(0, "21500")
            m_dlg.cost_entry.delete(0, "end")
            m_dlg.cost_entry.insert(0, "149.75")
            m_dlg.invoice_entry.insert(0, "INV-501")
            m_dlg._save()

            self.assertEqual(
                self.vehicle_service.get_vehicle(vehicles[0].vehicle_id).current_odometer, 21500
            )
            self.assertEqual(
                self.schedule_service.get_schedule(sched.schedule_id).schedule_status, "Completed"
            )
            self.assertEqual(len(self.schedule_service.list_schedules(schedule_status="Pending")), 1)

            # 8. Dashboard reflects real SQLite KPIs immediately.
            self.app.show_view("dashboard")
            self.assertEqual(dash.card_vehicles._value_label.cget("text"), "1")
            self.assertEqual(dash.card_services._value_label.cget("text"), "1")
            self.assertEqual(dash.card_expenses._value_label.cget("text"), "$149.75")

            # 9. Service History populates timeline & summary strip.
            self.app.open_vehicle_history(vehicles[0].vehicle_id)
            h_view = self.app._views["history"]
            self.assertEqual(h_view.card_total._value_label.cget("text"), "1")
            self.assertEqual(h_view.card_cost._value_label.cget("text"), "$149.75")
            first_row = h_view.table.tree.get_children()[0]
            h_view.table.tree.selection_set(first_row)
            h_view._show_details(h_view.table.get_selected_payload())
            self.assertIn("INV-501", h_view.detail_box.get("1.0", "end"))

            # 10. Expenses view reflects real database totals & category bar chart.
            self.app.show_view("expenses")
            e_view = self.app._views["expenses"]
            self.assertEqual(e_view.card_total._value_label.cget("text"), "$149.75")
            self.assertEqual(len(e_view.vehicle_table.tree.get_children()), 1)
            self.assertEqual(len(e_view.month_table.tree.get_children()), 1)

            # 11. Reports view generates both reports & exports real CSV/TXT files.
            self.app.show_view("reports")
            r_view = self.app._views["reports"]
            r_view.generate_report()
            self.assertIn("MAINTENANCE SUMMARY REPORT", r_view.preview_box.get("1.0", "end"))
            r_view.report_type_menu.set("Expense Summary Report")
            r_view.generate_report()
            self.assertIn("$149.75", r_view.preview_box.get("1.0", "end"))

            csv_target = self.root / "out.csv"
            txt_target = self.root / "out.txt"
            with patch(
                "gui.views.reports_view.filedialog.asksaveasfilename",
                side_effect=[str(csv_target), str(txt_target)],
            ):
                r_view._export_csv()
                r_view._export_txt()
            self.assertTrue(csv_target.exists())
            self.assertTrue(txt_target.exists())

            # 12. Deleting a vehicle WITH service history triggers guarded error (not crash).
            self.app.show_view("vehicles")
            v_item = v_view.table.tree.get_children()[0]
            v_view.table.tree.selection_set(v_item)
            mock_error.reset_mock()
            v_view._delete_selected()
            self.assertTrue(mock_error.called)
            self.assertEqual(len(self.vehicle_service.list_vehicles()), 1)

            # 13. Unselected edit shows warning dialog rather than crashing.
            v_view.table.tree.selection_remove(v_item)
            mock_warn.reset_mock()
            v_view.open_edit_dialog()
            self.assertTrue(mock_warn.called)

            # 14. Settings preference update persists JSON & switches theme cleanly.
            self.app.show_view("settings")
            s_view.currency_entry.delete(0, "end")
            s_view.currency_entry.insert(0, "EUR ")
            s_view.theme_menu.set("Dark")
            s_view._save_preferences()
            self.assertEqual(self.settings_service.get("currency_symbol"), "EUR")
            self.assertEqual(self.settings_service.get("appearance_mode"), "Dark")


if __name__ == "__main__":
    unittest.main()
