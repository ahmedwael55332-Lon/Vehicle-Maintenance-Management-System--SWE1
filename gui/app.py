"""Main CustomTkinter application window shell with sidebar navigation and view wiring."""

import traceback
from typing import Any
import customtkinter as ctk

from gui.components.dialogs import show_error
from gui.theme import BTN_RADIUS, COLORS, font
from gui.views.dashboard_view import DashboardView
from gui.views.expenses_view import ExpensesView
from gui.views.history_view import HistoryView
from gui.views.maintenance_view import MaintenanceView
from gui.views.reports_view import ReportsView
from gui.views.schedules_view import SchedulesView
from gui.views.settings_view import SettingsView
from gui.views.vehicles_view import VehiclesView
from services.lookup_service import LookupService
from services.maintenance_service import MaintenanceService
from services.report_service import ReportService
from services.sample_data_service import SampleDataService
from services.schedule_service import ScheduleService
from services.settings_service import SettingsService
from services.vehicle_service import VehicleService
from utils.logger import get_logger

# Immutable navigation descriptor tuple: (view_key, label)
NAV_ITEMS: tuple[tuple[str, str], ...] = (
    ("dashboard", "Dashboard"),
    ("vehicles", "Vehicles"),
    ("maintenance", "Maintenance Records"),
    ("schedules", "Scheduling"),
    ("history", "Service History"),
    ("expenses", "Expenses"),
    ("reports", "Reports"),
    ("settings", "Settings"),
)


class VehicleMaintenanceApp(ctk.CTk):
    """Top-level desktop window integrating all module views and OOP services."""

    def __init__(
        self,
        settings_service: SettingsService,
        lookup_service: LookupService,
        vehicle_service: VehicleService,
        schedule_service: ScheduleService,
        maintenance_service: MaintenanceService,
        report_service: ReportService,
        sample_data_service: SampleDataService | None = None,
    ) -> None:
        self.settings_service = settings_service
        self.lookup_service = lookup_service
        self.vehicle_service = vehicle_service
        self.schedule_service = schedule_service
        self.maintenance_service = maintenance_service
        self.report_service = report_service
        self.sample_data_service = sample_data_service
        self.logger = get_logger()

        ctk.set_appearance_mode(str(self.settings_service.get("appearance_mode", "System")))
        ctk.set_default_color_theme(str(self.settings_service.get("color_theme", "blue")))

        super().__init__()
        self.title(str(self.settings_service.get("app_name", "Vehicle Maintenance Management System")))
        self.geometry("1260x760")
        self.minsize(1040, 640)
        self.configure(fg_color=COLORS["bg"])

        # Catch unexpected Tkinter callback exceptions safely without crashing silently.
        self.report_callback_exception = self._handle_callback_exception

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._views: dict[str, ctk.CTkFrame] = {}
        self._active_view_key = ""

        self._build_sidebar()
        self._build_content_area()
        self.notify_data_changed()
        self.show_view("dashboard")

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=230, corner_radius=0, fg_color=COLORS["sidebar"])
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(10, weight=1)

        # ---- Brand Header ----
        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=18, pady=(20, 14))
        ctk.CTkLabel(
            brand,
            text="Vehicle Log",
            font=font(16, "bold"),
            text_color="#E6EAF0",
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            brand,
            text="Maintenance Manager",
            font=font(11),
            text_color=COLORS["sidebar_muted"],
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(1, 0))

        # Subtle divider line
        ctk.CTkFrame(sidebar, height=1, fg_color="#2E3440").grid(
            row=1, column=0, sticky="ew", padx=16, pady=(0, 10)
        )

        # ---- Navigation Buttons ----
        for idx, (key, label) in enumerate(NAV_ITEMS):
            btn = ctk.CTkButton(
                sidebar,
                text=f"  {label}",
                anchor="w",
                height=38,
                corner_radius=BTN_RADIUS,
                font=font(13),
                fg_color="transparent",
                hover_color=COLORS["sidebar_hover"],
                text_color=COLORS["sidebar_text"],
                command=lambda k=key: self.show_view(k),
            )
            btn.grid(row=2 + idx, column=0, sticky="ew", padx=12, pady=3)
            self._nav_buttons[key] = btn

        # ---- Footer Status & Quick Theme Toggle ----
        footer = ctk.CTkFrame(sidebar, fg_color="transparent")
        footer.grid(row=11, column=0, sticky="ew", padx=14, pady=(8, 16))
        footer.grid_columnconfigure(0, weight=1)

        self._overdue_badge = ctk.CTkLabel(
            footer,
            text="All schedules up to date",
            font=font(11),
            text_color="#6EE7B7",
            anchor="w",
        )
        self._overdue_badge.grid(row=0, column=0, sticky="w", pady=(0, 8))

        ctk.CTkButton(
            footer,
            text="Switch theme",
            height=30,
            corner_radius=BTN_RADIUS,
            font=font(11),
            fg_color="#2B313C",
            hover_color="#38404E",
            text_color="#D8DCE2",
            command=self._toggle_theme,
        ).grid(row=1, column=0, sticky="ew")

    def _build_content_area(self) -> None:
        container = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        container.grid(row=0, column=1, sticky="nsew")
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)

        self._views = {
            "dashboard": DashboardView(container, self),
            "vehicles": VehiclesView(container, self),
            "maintenance": MaintenanceView(container, self),
            "schedules": SchedulesView(container, self),
            "history": HistoryView(container, self),
            "expenses": ExpensesView(container, self),
            "reports": ReportsView(container, self),
            "settings": SettingsView(container, self),
        }

        for view in self._views.values():
            view.grid(row=0, column=0, sticky="nsew")
            view.grid_remove()

    def show_view(self, view_key: str) -> None:
        """Switch the active screen, refresh its live data, and highlight sidebar state."""
        if view_key not in self._views:
            return

        if self._active_view_key and self._active_view_key in self._views:
            self._views[self._active_view_key].grid_remove()

        self._active_view_key = view_key
        target = self._views[view_key]
        target.grid()
        target.refresh()

        for key, btn in self._nav_buttons.items():
            if key == view_key:
                btn.configure(
                    fg_color=COLORS["sidebar_active"],
                    text_color="#FFFFFF",
                    font=font(13, "bold"),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLORS["sidebar_text"],
                    font=font(13, "normal"),
                )

    def notify_data_changed(self) -> None:
        """Refresh the sidebar overdue indicator and active view after any DB change."""
        settings = self.settings_service.get_all()
        summary = self.report_service.get_dashboard_summary(settings)
        overdue = int(summary["overdue_count"])
        due_soon = int(summary["due_soon_count"])

        if overdue > 0:
            self._overdue_badge.configure(
                text=f"{overdue} overdue task{'s' if overdue != 1 else ''}",
                text_color="#FCA5A5",
            )
        elif due_soon > 0:
            self._overdue_badge.configure(
                text=f"{due_soon} task{'s' if due_soon != 1 else ''} due soon",
                text_color="#FCD34D",
            )
        else:
            self._overdue_badge.configure(
                text="All schedules up to date",
                text_color="#6EE7B7",
            )

        if self._active_view_key in self._views:
            self._views[self._active_view_key].refresh()

    def open_view_and_action(self, view_key: str, action: str) -> None:
        """Navigate to a module screen and immediately open its Add modal."""
        self.show_view(view_key)
        view = self._views.get(view_key)
        if action == "add" and hasattr(view, "open_add_dialog"):
            self.after(60, view.open_add_dialog)

    def open_vehicle_history(self, vehicle_id: int) -> None:
        """Jump straight to Service History pre-selected on a chosen vehicle."""
        self.show_view("history")
        history_view: HistoryView = self._views["history"]  # type: ignore[assignment]
        history_view.select_vehicle(vehicle_id)

    def open_log_maintenance_from_schedule(self, prefill: dict[str, Any]) -> None:
        """Navigate to Maintenance Records and open the Log Service form pre-filled."""
        self.show_view("maintenance")
        maint_view: MaintenanceView = self._views["maintenance"]  # type: ignore[assignment]
        self.after(60, lambda: maint_view.open_add_dialog(prefill=prefill))

    def _toggle_theme(self) -> None:
        current = ctk.get_appearance_mode().lower()
        next_mode = "Light" if current == "dark" else "Dark"
        ctk.set_appearance_mode(next_mode)
        self.settings_service.update({"appearance_mode": next_mode})
        self.apply_theme_to_all_views()

    def apply_theme_to_all_views(self) -> None:
        """Refresh ttk.Treeview styles across all views after a Light/Dark toggle."""
        for view in self._views.values():
            if hasattr(view, "apply_theme"):
                view.apply_theme()

    def _handle_callback_exception(self, exc_type: Any, exc_value: Any, exc_tb: Any) -> None:
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        self.logger.error("Unhandled GUI callback exception:\n%s", details)
        show_error(
            "An unexpected error occurred while performing that action.\n"
            "Technical details were saved to data/app.log.",
            title="Unexpected Error",
            parent=self,
        )
