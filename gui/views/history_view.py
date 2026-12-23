"""Service History view displaying chronological per-vehicle maintenance timelines."""

from typing import Any
import customtkinter as ctk

from gui.components.data_table import DataTable
from gui.components.stat_card import StatCard
from gui.theme import COLORS, CORNER_RADIUS, INPUT_HEIGHT, PAD_CARD, PAD_PAGE, font
from models.maintenance_record import MaintenanceRecord
from utils.string_helpers import format_currency, truncate_preview


class HistoryView(ctk.CTkFrame):
    """Per-vehicle maintenance history timeline with summary KPIs and detail inspector."""

    def __init__(self, master: ctk.CTkBaseClass, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._vehicle_map: dict[str, int] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # ---- Header & Controls ----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=PAD_PAGE, pady=(PAD_PAGE, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="Service History", font=font(24, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Inspect complete chronological maintenance timelines for each vehicle",
            font=font(12),
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        selector_bar = ctk.CTkFrame(self, fg_color="transparent")
        selector_bar.grid(row=1, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 10))
        selector_bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            selector_bar, text="Select Vehicle:", font=font(12, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=0, padx=(0, 8))

        self.vehicle_menu = ctk.CTkOptionMenu(
            selector_bar,
            values=["No vehicles available"],
            width=290,
            height=INPUT_HEIGHT,
            command=lambda _v: self.refresh(),
        )
        self.vehicle_menu.grid(row=0, column=1, sticky="w")

        self.sort_menu = ctk.CTkOptionMenu(
            selector_bar,
            values=["Newest First", "Oldest First"],
            width=140,
            height=INPUT_HEIGHT,
            command=lambda _v: self.refresh(),
        )
        self.sort_menu.set("Newest First")
        self.sort_menu.grid(row=0, column=2, sticky="e")

        # ---- Summary KPI Strip ----
        kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        kpi_row.grid(row=2, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 10))
        for col in range(4):
            kpi_row.grid_columnconfigure(col, weight=1, uniform="hkpi")

        self.card_total = StatCard(kpi_row, "COMPLETED SERVICES", "0", "Selected vehicle", COLORS["primary"])
        self.card_total.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.card_last = StatCard(kpi_row, "LAST SERVICE DATE", "—", "Most recent log", COLORS["info"])
        self.card_last.grid(row=0, column=1, sticky="ew", padx=6)
        self.card_cost = StatCard(kpi_row, "CUMULATIVE COST", "$0.00", "Total spent", COLORS["success"])
        self.card_cost.grid(row=0, column=2, sticky="ew", padx=6)
        self.card_avg = StatCard(kpi_row, "AVERAGE SERVICE COST", "$0.00", "Per record", COLORS["warning"])
        self.card_avg.grid(row=0, column=3, sticky="ew", padx=(6, 0))

        # ---- Timeline Table ----
        self.table = DataTable(
            self,
            columns=(
                ("date", "Date", 95, "center"),
                ("odometer", "Odometer", 110, "e"),
                ("category", "Category", 130, "w"),
                ("provider", "Provider", 130, "w"),
                ("cost", "Cost", 95, "e"),
                ("invoice", "Invoice", 95, "w"),
                ("desc", "Work Performed", 240, "w"),
            ),
            empty_message="Select a vehicle to view its completed service history.",
            on_select=self._show_details,
            height=9,
        )
        self.table.grid(row=3, column=0, sticky="nsew", padx=PAD_PAGE, pady=(0, 10))

        # ---- Detail & Coverage Panel ----
        detail_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=CORNER_RADIUS,
            border_width=1,
            border_color=COLORS["border"],
        )
        detail_card.grid(row=4, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, PAD_PAGE))
        detail_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            detail_card,
            text="Selected Service Details & Category Coverage",
            font=font(13, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=PAD_CARD, pady=(12, 4))

        self.coverage_label = ctk.CTkLabel(
            detail_card,
            text="",
            font=font(11),
            text_color=COLORS["text_muted"],
            anchor="w",
            wraplength=920,
            justify="left",
        )
        self.coverage_label.grid(row=1, column=0, sticky="ew", padx=PAD_CARD, pady=(0, 6))

        self.detail_box = ctk.CTkTextbox(detail_card, height=84, font=font(12))
        self.detail_box.grid(row=2, column=0, sticky="ew", padx=PAD_CARD, pady=(0, 12))
        self._set_detail_text("Click any service row above to inspect its full description and notes.")

    def select_vehicle(self, vehicle_id: int) -> None:
        """Select a specific vehicle programmatically (used from Vehicles view)."""
        self._reload_vehicles()
        for label, vid in self._vehicle_map.items():
            if vid == vehicle_id:
                self.vehicle_menu.set(label)
                break
        self.refresh()

    def _reload_vehicles(self) -> None:
        current_label = self.vehicle_menu.get()
        vehicles = self.app.vehicle_service.list_vehicles()
        self._vehicle_map = {v.display_name: v.vehicle_id for v in vehicles}
        labels = list(self._vehicle_map.keys())
        if not labels:
            self.vehicle_menu.configure(values=["No vehicles available"])
            self.vehicle_menu.set("No vehicles available")
            return
        self.vehicle_menu.configure(values=labels)
        if current_label in self._vehicle_map:
            self.vehicle_menu.set(current_label)
        else:
            self.vehicle_menu.set(labels[0])

    def refresh(self) -> None:
        self._reload_vehicles()
        currency = self.app.settings_service.get("currency_symbol", "$")
        unit = self.app.settings_service.get("distance_unit", "km")
        vehicle_id = self._vehicle_map.get(self.vehicle_menu.get())

        if vehicle_id is None:
            self.card_total.update_data("0")
            self.card_last.update_data("—")
            self.card_cost.update_data(format_currency(0.0, currency))
            self.card_avg.update_data(format_currency(0.0, currency))
            self.coverage_label.configure(text="")
            self.table.set_rows([], empty_message="No vehicles registered yet.")
            self._set_detail_text("Add a vehicle first to track service history.")
            return

        newest_first = self.sort_menu.get() == "Newest First"
        records = self.app.maintenance_service.get_vehicle_history(
            vehicle_id, newest_first=newest_first
        )
        summary = self.app.maintenance_service.get_vehicle_history_summary(vehicle_id)
        coverage = self.app.report_service.get_category_coverage(vehicle_id)

        self.card_total.update_data(str(summary["total_services"]))
        self.card_last.update_data(summary["last_service_date"] or "—")
        self.card_cost.update_data(format_currency(summary["total_cost"], currency))
        self.card_avg.update_data(format_currency(summary["average_cost"], currency))

        completed_text = ", ".join(sorted(coverage["completed"])) if coverage["completed"] else "None yet"
        pending_only = sorted(coverage["scheduled_not_yet_completed"])
        pending_text = ", ".join(pending_only) if pending_only else "None"
        self.coverage_label.configure(
            text=f"Serviced Categories: {completed_text}   |   Scheduled (not yet completed): {pending_text}"
        )

        rows = [
            (
                (
                    r.service_date,
                    f"{r.odometer_at_service:,} {unit}",
                    r.category_name or "",
                    r.provider_name or "DIY",
                    format_currency(r.cost, currency),
                    r.invoice_ref or "—",
                    truncate_preview(r.description, 45),
                ),
                r,
                None,
            )
            for r in records
        ]
        self.table.set_rows(
            rows,
            empty_message="No completed service history recorded for this vehicle yet.",
        )
        if records:
            self._set_detail_text("Click any service row above to inspect its full description and notes.")
        else:
            self._set_detail_text("No service records yet for the selected vehicle.")

    def _show_details(self, record: MaintenanceRecord | None) -> None:
        if record is None:
            return
        currency = self.app.settings_service.get("currency_symbol", "$")
        unit = self.app.settings_service.get("distance_unit", "km")
        lines = [
            f"Date: {record.service_date}   |   Odometer: {record.odometer_at_service:,} {unit}   "
            f"|   Cost: {format_currency(record.cost, currency)}   "
            f"|   Invoice: {record.invoice_ref or 'N/A'}",
            f"Category: {record.category_name or 'N/A'}   |   Provider: {record.provider_name or 'DIY / Unspecified'}",
            f"Description: {record.description}",
        ]
        if record.notes:
            lines.append(f"Notes: {record.notes}")
        self._set_detail_text("\n".join(lines))

    def _set_detail_text(self, text: str) -> None:
        self.detail_box.configure(state="normal")
        self.detail_box.delete("1.0", "end")
        self.detail_box.insert("1.0", text)
        self.detail_box.configure(state="disabled")

    def apply_theme(self) -> None:
        self.table.apply_theme()
