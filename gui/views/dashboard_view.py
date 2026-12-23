"""Simple Dashboard view showing live counts, due alerts, and recent services."""

from typing import Any
import customtkinter as ctk

from gui.components.data_table import DataTable
from gui.components.stat_card import StatCard
from gui.theme import BTN_RADIUS, COLORS, PAD_PAGE, font
from utils.string_helpers import format_currency, truncate_preview


class DashboardView(ctk.CTkFrame):
    """Minimal landing screen backed by live SQLite data."""

    def __init__(self, master: ctk.CTkBaseClass, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header: title and one primary button
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=PAD_PAGE, pady=(PAD_PAGE, 12))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Dashboard",
            font=font(20, "bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            header,
            text="+ Log service",
            height=32,
            width=112,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self.app.open_view_and_action("maintenance", "add"),
        ).grid(row=0, column=1, sticky="e")

        # Single row of 5 plain numbers
        stats = ctk.CTkFrame(self, fg_color="transparent")
        stats.grid(row=1, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 14))
        for col in range(5):
            stats.grid_columnconfigure(col, weight=1, uniform="kpi")

        self.card_vehicles = StatCard(stats, "Vehicles", "0")
        self.card_vehicles.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.card_overdue = StatCard(stats, "Overdue", "0")
        self.card_overdue.grid(row=0, column=1, sticky="ew", padx=6)

        self.card_due_soon = StatCard(stats, "Due soon", "0")
        self.card_due_soon.grid(row=0, column=2, sticky="ew", padx=6)

        self.card_services = StatCard(stats, "Services", "0")
        self.card_services.grid(row=0, column=3, sticky="ew", padx=6)

        self.card_expenses = StatCard(stats, "Total spend", "$0.00")
        self.card_expenses.grid(row=0, column=4, sticky="ew", padx=(6, 0))

        # Two plain tables
        tables = ctk.CTkFrame(self, fg_color="transparent")
        tables.grid(row=2, column=0, sticky="nsew", padx=PAD_PAGE, pady=(0, PAD_PAGE))
        tables.grid_columnconfigure(0, weight=1)
        tables.grid_columnconfigure(1, weight=1)
        tables.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            tables,
            text="Due & overdue",
            font=font(13, "bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        ctk.CTkLabel(
            tables,
            text="Recent services",
            font=font(13, "bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 6))

        self.alerts_table = DataTable(
            tables,
            columns=(
                ("status", "Status", 82, "center"),
                ("plate", "Plate", 86, "w"),
                ("title", "Task", 150, "w"),
                ("due", "Due", 120, "w"),
            ),
            empty_message="Nothing due.",
            on_double_click=lambda _s: self.app.show_view("schedules"),
            height=12,
        )
        self.alerts_table.grid(row=1, column=0, sticky="nsew", padx=(0, 6))

        self.recent_table = DataTable(
            tables,
            columns=(
                ("date", "Date", 88, "center"),
                ("plate", "Plate", 84, "w"),
                ("category", "Category", 118, "w"),
                ("cost", "Cost", 82, "e"),
                ("desc", "Description", 140, "w"),
            ),
            empty_message="No records yet.",
            on_double_click=lambda _r: self.app.show_view("maintenance"),
            height=12,
        )
        self.recent_table.grid(row=1, column=1, sticky="nsew", padx=(6, 0))

    def refresh(self) -> None:
        """Reload live statistics, alerts, and recent services from SQLite."""
        settings = self.app.settings_service.get_all()
        currency = settings.get("currency_symbol", "$")
        unit = settings.get("distance_unit", "km")
        summary = self.app.report_service.get_dashboard_summary(settings)

        self.card_vehicles.update_data(str(summary["total_vehicles"]))
        self.card_overdue.update_data(
            str(summary["overdue_count"]),
            accent_color=COLORS["danger"] if summary["overdue_count"] else COLORS["text"],
        )
        self.card_due_soon.update_data(
            str(summary["due_soon_count"]),
            accent_color=COLORS["warning"] if summary["due_soon_count"] else COLORS["text"],
        )
        self.card_services.update_data(str(summary["total_services"]))
        self.card_expenses.update_data(format_currency(summary["total_expenses"], currency))

        alert_rows = []
        for s in summary["alerts"]:
            parts = []
            if s.due_date:
                parts.append(s.due_date)
            if s.due_odometer is not None:
                parts.append(f"{s.due_odometer:,} {unit}")
            alert_rows.append(
                (
                    (s.urgency_status or "Pending", s.plate_number or "", s.title, " · ".join(parts)),
                    s,
                    s.urgency_status,
                )
            )
        self.alerts_table.set_rows(alert_rows)

        recent_rows = [
            (
                (
                    r.service_date,
                    r.plate_number or "",
                    r.category_name or "",
                    format_currency(r.cost, currency),
                    truncate_preview(r.description, 32),
                ),
                r,
                None,
            )
            for r in summary["recent_records"]
        ]
        self.recent_table.set_rows(recent_rows)

    def apply_theme(self) -> None:
        self.alerts_table.apply_theme()
        self.recent_table.apply_theme()
