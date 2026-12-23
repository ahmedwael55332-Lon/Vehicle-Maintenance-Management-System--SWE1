"""Expenses Tracking view showing KPI totals, category bar chart, vehicle and monthly breakdowns."""

from typing import Any
import customtkinter as ctk

from gui.components.data_table import DataTable
from gui.components.dialogs import show_error
from gui.components.stat_card import StatCard
from gui.theme import BTN_RADIUS, COLORS, CORNER_RADIUS, INPUT_HEIGHT, PAD_CARD, PAD_PAGE, font
from utils.exceptions import AppError
from utils.string_helpers import format_currency


class ExpensesView(ctk.CTkFrame):
    """Dedicated financial view aggregating maintenance costs by category, vehicle, and month."""

    def __init__(self, master: ctk.CTkBaseClass, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._vehicle_filter_map: dict[str, int | None] = {"All Vehicles": None}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # ---- Header ----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=PAD_PAGE, pady=(PAD_PAGE, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="Expenses", font=font(24, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Track maintenance spending totals and breakdowns by category, vehicle, and month",
            font=font(12),
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # ---- Filters ----
        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.grid(row=1, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 10))

        self.vehicle_filter = ctk.CTkOptionMenu(
            filters, values=["All Vehicles"], width=210, height=INPUT_HEIGHT, command=lambda _v: self.refresh()
        )
        self.vehicle_filter.grid(row=0, column=0, padx=(0, 8))

        self.from_entry = ctk.CTkEntry(filters, width=128, height=INPUT_HEIGHT, placeholder_text="From YYYY-MM-DD")
        self.from_entry.grid(row=0, column=1, padx=(0, 6))
        self.from_entry.bind("<Return>", lambda _e: self.refresh())
        self.to_entry = ctk.CTkEntry(filters, width=128, height=INPUT_HEIGHT, placeholder_text="To YYYY-MM-DD")
        self.to_entry.grid(row=0, column=2, padx=(0, 8))
        self.to_entry.bind("<Return>", lambda _e: self.refresh())

        ctk.CTkButton(
            filters,
            text="Apply",
            width=80,
            height=INPUT_HEIGHT,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self.refresh,
        ).grid(row=0, column=3, padx=(0, 6))

        ctk.CTkButton(
            filters,
            text="Reset",
            width=74,
            height=INPUT_HEIGHT,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["secondary_hover"],
            text_color=COLORS["secondary_text"],
            command=self._reset_filters,
        ).grid(row=0, column=4)

        # ---- KPI Row ----
        kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        kpi_row.grid(row=2, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 12))
        for col in range(4):
            kpi_row.grid_columnconfigure(col, weight=1, uniform="ekpi")

        self.card_total = StatCard(kpi_row, "TOTAL EXPENSES", "$0.00", "Filtered period", COLORS["success"])
        self.card_total.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.card_count = StatCard(kpi_row, "SERVICE COUNT", "0", "Recorded services", COLORS["primary"])
        self.card_count.grid(row=0, column=1, sticky="ew", padx=6)
        self.card_avg = StatCard(kpi_row, "AVERAGE COST", "$0.00", "Per service", COLORS["info"])
        self.card_avg.grid(row=0, column=2, sticky="ew", padx=6)
        self.card_max = StatCard(kpi_row, "HIGHEST SERVICE", "$0.00", "Single largest expense", COLORS["warning"])
        self.card_max.grid(row=0, column=3, sticky="ew", padx=(6, 0))

        # ---- Main Content Grid ----
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=3, column=0, sticky="nsew", padx=PAD_PAGE, pady=(0, PAD_PAGE))
        content.grid_columnconfigure(0, weight=1, uniform="econtent")
        content.grid_columnconfigure(1, weight=1, uniform="econtent")
        content.grid_rowconfigure(1, weight=1)
        content.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(
            content, text="Spending by Category", font=font(14, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        self.category_bars_frame = ctk.CTkScrollableFrame(
            content,
            fg_color=COLORS["surface"],
            corner_radius=CORNER_RADIUS,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.category_bars_frame.grid(row=1, column=0, rowspan=3, sticky="nsew", padx=(0, 8))
        self.category_bars_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            content, text="Spending by Vehicle", font=font(14, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=1, sticky="w", padx=(8, 0), pady=(0, 6))

        self.vehicle_table = DataTable(
            content,
            columns=(
                ("vehicle", "Vehicle", 200, "w"),
                ("count", "Services", 75, "center"),
                ("total", "Total Spend", 110, "e"),
            ),
            empty_message="No expense data for the selected filters.",
            height=5,
        )
        self.vehicle_table.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 10))

        ctk.CTkLabel(
            content, text="Spending by Month (YYYY-MM)", font=font(14, "bold"), text_color=COLORS["text"]
        ).grid(row=2, column=1, sticky="w", padx=(8, 0), pady=(0, 6))

        self.month_table = DataTable(
            content,
            columns=(
                ("period", "Month (YYYY-MM)", 140, "center"),
                ("total", "Total Spend", 130, "e"),
            ),
            empty_message="No monthly spending records found.",
            height=5,
        )
        self.month_table.grid(row=3, column=1, sticky="nsew", padx=(8, 0))

    def _reload_vehicles(self) -> None:
        current = self.vehicle_filter.get()
        self._vehicle_filter_map = {"All Vehicles": None}
        for v in self.app.vehicle_service.list_vehicles():
            self._vehicle_filter_map[v.display_name] = v.vehicle_id
        self.vehicle_filter.configure(values=list(self._vehicle_filter_map.keys()))
        self.vehicle_filter.set(current if current in self._vehicle_filter_map else "All Vehicles")

    def _reset_filters(self) -> None:
        self.vehicle_filter.set("All Vehicles")
        self.from_entry.delete(0, "end")
        self.to_entry.delete(0, "end")
        self.refresh()

    def refresh(self) -> None:
        self._reload_vehicles()
        currency = self.app.settings_service.get("currency_symbol", "$")
        vehicle_id = self._vehicle_filter_map.get(self.vehicle_filter.get())
        start_date = self.from_entry.get().strip() or None
        end_date = self.to_entry.get().strip() or None

        try:
            overview = self.app.report_service.get_expense_overview(vehicle_id, start_date, end_date)
        except AppError as exc:
            show_error(str(exc), "Invalid Filter", parent=self)
            return

        summary = overview["summary"]
        by_category = overview["by_category"]
        by_vehicle = overview["by_vehicle"]
        by_month = overview["by_month"]

        self.card_total.update_data(format_currency(summary["total_cost"], currency))
        self.card_count.update_data(str(summary["service_count"]))
        self.card_avg.update_data(format_currency(summary["average_cost"], currency))
        self.card_max.update_data(format_currency(summary["max_cost"], currency))

        self._render_category_bars(by_category, summary["total_cost"], currency)

        self.vehicle_table.set_rows(
            [
                (
                    (
                        item["vehicle_label"],
                        item["service_count"],
                        format_currency(item["total_cost"], currency),
                    ),
                    item,
                    None,
                )
                for item in by_vehicle
            ]
        )
        self.month_table.set_rows(
            [
                ((period, format_currency(amount, currency)), period, None)
                for period, amount in by_month.items()
            ]
        )

    def _render_category_bars(
        self,
        by_category: dict[str, float],
        total_cost: float,
        currency: str,
    ) -> None:
        for child in self.category_bars_frame.winfo_children():
            child.destroy()

        if not by_category:
            ctk.CTkLabel(
                self.category_bars_frame,
                text="No maintenance expenses recorded for the selected filters.",
                font=font(12),
                text_color=COLORS["text_muted"],
                wraplength=340,
            ).grid(row=0, column=0, padx=PAD_CARD, pady=24)
            return

        for idx, (cat_name, amount) in enumerate(by_category.items()):
            ratio = (amount / total_cost) if total_cost > 0 else 0.0
            percent = ratio * 100.0

            row_frame = ctk.CTkFrame(self.category_bars_frame, fg_color="transparent")
            row_frame.grid(row=idx, column=0, sticky="ew", padx=12, pady=(8 if idx == 0 else 4, 6))
            row_frame.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                row_frame,
                text=cat_name,
                font=font(12, "bold"),
                text_color=COLORS["text"],
                anchor="w",
            ).grid(row=0, column=0, sticky="w")

            ctk.CTkLabel(
                row_frame,
                text=f"{format_currency(amount, currency)} ({percent:.1f}%)",
                font=font(11),
                text_color=COLORS["text_muted"],
                anchor="e",
            ).grid(row=0, column=1, sticky="e")

            bar = ctk.CTkProgressBar(
                row_frame,
                height=10,
                corner_radius=6,
                progress_color=COLORS["primary"],
            )
            bar.set(min(1.0, max(0.0, ratio)))
            bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))

    def apply_theme(self) -> None:
        self.vehicle_table.apply_theme()
        self.month_table.apply_theme()
