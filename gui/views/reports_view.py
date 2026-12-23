"""Reports view for generating, previewing, and exporting Maintenance & Expense reports."""

from tkinter import filedialog
from typing import Any
import customtkinter as ctk

from gui.components.dialogs import show_error, show_success, show_warning
from gui.theme import BTN_RADIUS, COLORS, CORNER_RADIUS, INPUT_HEIGHT, PAD_CARD, PAD_PAGE, font
from utils.exceptions import AppError


class ReportsView(ctk.CTkFrame):
    """Generates formatted reports from live SQLite data with CSV and TXT file export."""

    def __init__(self, master: ctk.CTkBaseClass, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._vehicle_map: dict[str, int | None] = {"All Vehicles": None}
        self._current_report: dict[str, Any] | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # ---- Header ----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=PAD_PAGE, pady=(PAD_PAGE, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="Reports", font=font(24, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Generate maintenance and expense summaries and export them to CSV or TXT files",
            font=font(12),
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # ---- Controls Card ----
        controls = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=CORNER_RADIUS,
            border_width=1,
            border_color=COLORS["border"],
        )
        controls.grid(row=1, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 12))

        ctk.CTkLabel(controls, text="Report Type:", font=font(12, "bold"), text_color=COLORS["text"]).grid(
            row=0, column=0, padx=(PAD_CARD, 6), pady=12
        )
        self.report_type_menu = ctk.CTkOptionMenu(
            controls,
            values=["Maintenance Summary Report", "Expense Summary Report"],
            width=220,
            height=INPUT_HEIGHT,
            command=lambda _v: self._on_report_option_change(),
        )
        self.report_type_menu.grid(row=0, column=1, padx=(0, 12), pady=12)

        ctk.CTkLabel(controls, text="Scope:", font=font(12, "bold"), text_color=COLORS["text"]).grid(
            row=0, column=2, padx=(0, 6), pady=12
        )
        self.vehicle_menu = ctk.CTkOptionMenu(
            controls,
            values=["All Vehicles"],
            width=190,
            height=INPUT_HEIGHT,
            command=lambda _v: self._on_report_option_change(),
        )
        self.vehicle_menu.grid(row=0, column=3, padx=(0, 12), pady=12)

        self.from_entry = ctk.CTkEntry(controls, width=124, height=INPUT_HEIGHT, placeholder_text="From YYYY-MM-DD")
        self.from_entry.grid(row=0, column=4, padx=(0, 6), pady=12)
        self.from_entry.bind("<Return>", lambda _e: self.generate_report())
        self.to_entry = ctk.CTkEntry(controls, width=124, height=INPUT_HEIGHT, placeholder_text="To YYYY-MM-DD")
        self.to_entry.grid(row=0, column=5, padx=(0, 12), pady=12)
        self.to_entry.bind("<Return>", lambda _e: self.generate_report())

        ctk.CTkButton(
            controls,
            text="Generate Report",
            height=INPUT_HEIGHT,
            width=132,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self.generate_report,
        ).grid(row=0, column=6, padx=(0, PAD_CARD), pady=12)

        # ---- Preview Box ----
        preview_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=CORNER_RADIUS,
            border_width=1,
            border_color=COLORS["border"],
        )
        preview_card.grid(row=2, column=0, sticky="nsew", padx=PAD_PAGE, pady=(0, 10))
        preview_card.grid_columnconfigure(0, weight=1)
        preview_card.grid_rowconfigure(0, weight=1)

        self.preview_box = ctk.CTkTextbox(
            preview_card,
            font=font(12, mono=True),
            wrap="none",
        )
        self.preview_box.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        self._set_preview("Choose your report type and filters above, then click 'Generate Report'.")

        # ---- Export Footer ----
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, PAD_PAGE))
        footer.grid_columnconfigure(2, weight=1)

        ctk.CTkButton(
            footer,
            text="Export to CSV",
            width=130,
            height=36,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            command=self._export_csv,
        ).grid(row=0, column=0, padx=(0, 8))

        ctk.CTkButton(
            footer,
            text="Export to TXT",
            width=130,
            height=36,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["info"],
            hover_color="#0369A1",
            command=self._export_txt,
        ).grid(row=0, column=1)

        self.status_label = ctk.CTkLabel(
            footer, text="No report generated yet.", font=font(12), text_color=COLORS["text_muted"]
        )
        self.status_label.grid(row=0, column=2, sticky="e")

    def _on_report_option_change(self) -> None:
        if self._current_report is not None:
            self.generate_report(silent=True)

    def refresh(self) -> None:
        current = self.vehicle_menu.get()
        self._vehicle_map = {"All Vehicles": None}
        for v in self.app.vehicle_service.list_vehicles():
            self._vehicle_map[v.display_name] = v.vehicle_id
        self.vehicle_menu.configure(values=list(self._vehicle_map.keys()))
        self.vehicle_menu.set(current if current in self._vehicle_map else "All Vehicles")

        # Keep an already-generated report fresh after edits/deletes.
        if self._current_report is not None:
            self.generate_report(silent=True)

    def generate_report(self, silent: bool = False) -> None:
        settings = self.app.settings_service.get_all()
        vehicle_id = self._vehicle_map.get(self.vehicle_menu.get())
        start_date = self.from_entry.get().strip() or None
        end_date = self.to_entry.get().strip() or None
        report_type = self.report_type_menu.get()

        try:
            if report_type == "Maintenance Summary Report":
                report = self.app.report_service.generate_maintenance_report(
                    vehicle_id=vehicle_id,
                    start_date=start_date,
                    end_date=end_date,
                    settings=settings,
                )
            else:
                report = self.app.report_service.generate_expense_report(
                    vehicle_id=vehicle_id,
                    start_date=start_date,
                    end_date=end_date,
                )
        except AppError as exc:
            if not silent:
                show_error(str(exc), "Invalid Report Filter", parent=self)
            return

        self._current_report = report
        formatted = self.app.report_service.format_report_as_text(report, settings)
        self._set_preview(formatted)

        count = len(report["records"])
        self.status_label.configure(
            text=f"{report_type} ready ({count} service record{'s' if count != 1 else ''})."
        )

    def _export_csv(self) -> None:
        if self._current_report is None:
            show_warning("Please generate a report first before exporting.", parent=self)
            return
        if not self._current_report["records"]:
            show_warning("This report has no matching service records to export.", parent=self)
            return

        default_name = (
            "maintenance_report.csv"
            if self._current_report["report_type"] == "Maintenance Summary Report"
            else "expense_report.csv"
        )
        file_path = filedialog.asksaveasfilename(
            parent=self,
            title="Export Report as CSV",
            initialfile=default_name,
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not file_path:
            return
        try:
            saved_path = self.app.report_service.export_report_to_csv(
                self._current_report, file_path, overwrite=True
            )
        except AppError as exc:
            show_error(str(exc), "Export Failed", parent=self)
            return
        show_success(f"CSV report exported successfully to:\n{saved_path}", parent=self)

    def _export_txt(self) -> None:
        if self._current_report is None:
            show_warning("Please generate a report first before exporting.", parent=self)
            return
        default_name = (
            "maintenance_report.txt"
            if self._current_report["report_type"] == "Maintenance Summary Report"
            else "expense_report.txt"
        )
        file_path = filedialog.asksaveasfilename(
            parent=self,
            title="Export Report as Text",
            initialfile=default_name,
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not file_path:
            return
        try:
            saved_path = self.app.report_service.export_report_to_txt(
                self._current_report,
                file_path,
                self.app.settings_service.get_all(),
                overwrite=True,
            )
        except AppError as exc:
            show_error(str(exc), "Export Failed", parent=self)
            return
        show_success(f"Text report exported successfully to:\n{saved_path}", parent=self)

    def _set_preview(self, text: str) -> None:
        self.preview_box.configure(state="normal")
        self.preview_box.delete("1.0", "end")
        self.preview_box.insert("1.0", text)
        self.preview_box.configure(state="disabled")

    def apply_theme(self) -> None:
        pass
