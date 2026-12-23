"""Maintenance Records Management view (CRUD, multi-criteria filtering, schedule fulfillment)."""

from typing import Any
import customtkinter as ctk

from gui.components.data_table import DataTable
from gui.components.dialogs import (
    BaseModalDialog,
    ask_confirm,
    show_error,
    show_success,
    show_warning,
)
from gui.components.search_bar import SearchBar
from gui.theme import BTN_RADIUS, COLORS, INPUT_HEIGHT, PAD_PAGE, font
from models.maintenance_record import MaintenanceRecord
from utils.date_helpers import current_date_str
from utils.exceptions import AppError, DuplicateRecordError
from utils.string_helpers import format_currency, truncate_preview


class MaintenanceFormDialog(BaseModalDialog):
    """Modal form for adding or editing a completed maintenance record."""

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        app: Any,
        record: MaintenanceRecord | None = None,
        prefill: dict[str, Any] | None = None,
    ) -> None:
        self.app = app
        self.record = record
        self.linked_schedule_id: int | None = (
            record.schedule_id if record else (prefill.get("schedule_id") if prefill else None)
        )
        title = "Edit Maintenance Record" if record else "Log Completed Maintenance"
        super().__init__(parent, title=title, width=600, height=640)

        vehicles = self.app.vehicle_service.list_vehicles()
        categories = self.app.lookup_service.list_categories()
        providers = self.app.lookup_service.list_providers()

        self._vehicle_map = {v.display_name: v.vehicle_id for v in vehicles}
        self._vehicle_odometers = {v.display_name: v.current_odometer for v in vehicles}
        self._category_map = {c.name: c.category_id for c in categories}
        self._provider_map: dict[str, int | None] = {"None (DIY / Unspecified)": None}
        for p in providers:
            self._provider_map[p.name] = p.provider_id

        self.add_field_label(0, 0, "Vehicle *", columnspan=2)
        self.vehicle_menu = ctk.CTkOptionMenu(
            self.body,
            values=list(self._vehicle_map.keys()) or ["No vehicles available"],
            height=INPUT_HEIGHT,
            command=self._on_vehicle_change,
        )
        self.vehicle_menu.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14)

        self.add_field_label(2, 0, "Service Category *")
        self.add_field_label(2, 1, "Service Provider (Optional)")
        self.category_menu = ctk.CTkOptionMenu(
            self.body,
            values=list(self._category_map.keys()) or ["General"],
            height=INPUT_HEIGHT,
        )
        self.category_menu.grid(row=3, column=0, sticky="ew", padx=(14, 7))
        self.provider_menu = ctk.CTkOptionMenu(
            self.body,
            values=list(self._provider_map.keys()),
            height=INPUT_HEIGHT,
        )
        self.provider_menu.grid(row=3, column=1, sticky="ew", padx=(7, 14))

        unit = self.app.settings_service.get("distance_unit", "km")
        currency = self.app.settings_service.get("currency_symbol", "$")
        self.add_field_label(4, 0, "Service Date (YYYY-MM-DD) *")
        self.add_field_label(4, 1, f"Odometer at Service ({unit}) *")
        self.date_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="YYYY-MM-DD")
        self.date_entry.grid(row=5, column=0, sticky="ew", padx=(14, 7))
        self.odometer_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., 45500")
        self.odometer_entry.grid(row=5, column=1, sticky="ew", padx=(7, 14))

        self.add_field_label(6, 0, f"Cost ({currency}) *")
        self.add_field_label(6, 1, "Invoice / Receipt Ref (Optional)")
        self.cost_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., 85.50")
        self.cost_entry.grid(row=7, column=0, sticky="ew", padx=(14, 7))
        self.invoice_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., INV-2026-01")
        self.invoice_entry.grid(row=7, column=1, sticky="ew", padx=(7, 14))

        self.add_field_label(8, 0, "Work Performed / Description *", columnspan=2)
        self.desc_entry = ctk.CTkEntry(
            self.body, height=INPUT_HEIGHT, placeholder_text="e.g., Full synthetic oil and filter change"
        )
        self.desc_entry.grid(row=9, column=0, columnspan=2, sticky="ew", padx=14)

        self.add_field_label(10, 0, "Additional Notes (Optional)", columnspan=2)
        self.notes_box = ctk.CTkTextbox(self.body, height=85, font=font(12))
        self.notes_box.grid(row=11, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 8))

        self.auto_renew_var = ctk.BooleanVar(value=True)
        if record is None and self.linked_schedule_id is not None:
            ctk.CTkCheckBox(
                self.body,
                text="Auto-create next occurrence if linked schedule is recurring",
                variable=self.auto_renew_var,
                font=font(11),
            ).grid(row=12, column=0, columnspan=2, sticky="w", padx=14, pady=(4, 10))

        self._populate_fields(record, prefill, vehicles)

        self.footer.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(
            self.footer,
            text="Cancel",
            width=100,
            height=36,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["secondary_hover"],
            text_color=COLORS["secondary_text"],
            command=self.destroy,
        ).grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            self.footer,
            text="Save Changes" if record else "Log Service",
            width=130,
            height=36,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            command=lambda: self._save(allow_duplicate=False),
        ).grid(row=0, column=2)

    def _populate_fields(
        self,
        record: MaintenanceRecord | None,
        prefill: dict[str, Any] | None,
        vehicles: list[Any],
    ) -> None:
        id_to_vehicle_label = {vid: label for label, vid in self._vehicle_map.items()}
        id_to_cat_label = {cid: label for label, cid in self._category_map.items()}
        id_to_prov_label = {pid: label for label, pid in self._provider_map.items() if pid is not None}

        if record is not None:
            if record.vehicle_id in id_to_vehicle_label:
                self.vehicle_menu.set(id_to_vehicle_label[record.vehicle_id])
            if record.category_id in id_to_cat_label:
                self.category_menu.set(id_to_cat_label[record.category_id])
            self.provider_menu.set(id_to_prov_label.get(record.provider_id, "None (DIY / Unspecified)"))
            self.date_entry.insert(0, record.service_date)
            self.odometer_entry.insert(0, str(record.odometer_at_service))
            self.cost_entry.insert(0, f"{record.cost:.2f}")
            if record.invoice_ref:
                self.invoice_entry.insert(0, record.invoice_ref)
            self.desc_entry.insert(0, record.description)
            if record.notes:
                self.notes_box.insert("1.0", record.notes)
        elif prefill is not None:
            if prefill.get("vehicle_id") in id_to_vehicle_label:
                self.vehicle_menu.set(id_to_vehicle_label[prefill["vehicle_id"]])
            if prefill.get("category_id") in id_to_cat_label:
                self.category_menu.set(id_to_cat_label[prefill["category_id"]])
            self.provider_menu.set(
                id_to_prov_label.get(prefill.get("provider_id"), "None (DIY / Unspecified)")
            )
            self.date_entry.insert(0, current_date_str())
            self.odometer_entry.insert(0, str(prefill.get("odometer_at_service", 0)))
            self.cost_entry.insert(0, "0.00")
            self.desc_entry.insert(0, str(prefill.get("description", "")))
            if prefill.get("notes"):
                self.notes_box.insert("1.0", str(prefill["notes"]))
        else:
            self.date_entry.insert(0, current_date_str())
            if vehicles:
                self.odometer_entry.insert(0, str(vehicles[0].current_odometer))
            self.cost_entry.insert(0, "0.00")

    def _on_vehicle_change(self, selected_label: str) -> None:
        if self.record is None and selected_label in self._vehicle_odometers:
            self.odometer_entry.delete(0, "end")
            self.odometer_entry.insert(0, str(self._vehicle_odometers[selected_label]))

    def _save(self, allow_duplicate: bool = False) -> None:
        vehicle_id = self._vehicle_map.get(self.vehicle_menu.get())
        category_id = self._category_map.get(self.category_menu.get())
        if vehicle_id is None:
            show_error("Please register a vehicle before logging maintenance.", parent=self)
            return
        if category_id is None:
            show_error("Please select a valid service category.", parent=self)
            return

        provider_id = self._provider_map.get(self.provider_menu.get())
        service_date = self.date_entry.get()
        odometer = self.odometer_entry.get()
        cost = self.cost_entry.get()
        invoice_ref = self.invoice_entry.get()
        description = self.desc_entry.get()
        notes = self.notes_box.get("1.0", "end").strip()

        try:
            if self.record is None:
                outcome = self.app.maintenance_service.log_maintenance(
                    vehicle_id=vehicle_id,
                    category_id=category_id,
                    service_date=service_date,
                    odometer_at_service=odometer,
                    cost=cost,
                    description=description,
                    provider_id=provider_id,
                    schedule_id=self.linked_schedule_id,
                    invoice_ref=invoice_ref,
                    notes=notes,
                    allow_duplicate=allow_duplicate,
                    auto_renew_schedule=self.auto_renew_var.get(),
                )
                extra = []
                if outcome["odometer_updated"]:
                    extra.append("Vehicle odometer updated.")
                if outcome["renewed_schedule"] is not None:
                    extra.append("Next recurring schedule created automatically.")
                msg = "Maintenance record saved."
                if extra:
                    msg += "\n" + " ".join(extra)
            else:
                self.app.maintenance_service.update_record(
                    record_id=self.record.record_id,
                    vehicle_id=vehicle_id,
                    category_id=category_id,
                    service_date=service_date,
                    odometer_at_service=odometer,
                    cost=cost,
                    description=description,
                    provider_id=provider_id,
                    schedule_id=self.linked_schedule_id,
                    invoice_ref=invoice_ref,
                    notes=notes,
                )
                msg = "Maintenance record updated successfully."
        except DuplicateRecordError as exc:
            if ask_confirm(f"{exc}\n\nSave this record anyway?", title="Possible Duplicate", parent=self):
                self._save(allow_duplicate=True)
            return
        except AppError as exc:
            show_error(str(exc), "Validation / Save Error", parent=self)
            return

        self.app.notify_data_changed()
        show_success(msg, parent=self.app)
        self.destroy()


class MaintenanceView(ctk.CTkFrame):
    """Maintenance Records screen with multi-criteria filtering and CRUD actions."""

    def __init__(self, master: ctk.CTkBaseClass, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._vehicle_filter_map: dict[str, int | None] = {"All Vehicles": None}
        self._category_filter_map: dict[str, int | None] = {"All Categories": None}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # ---- Header ----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=PAD_PAGE, pady=(PAD_PAGE, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="Maintenance Records", font=font(24, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Record completed maintenance and repairs, track costs, and filter logs",
            font=font(12),
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkButton(
            header,
            text="+ Log Service",
            height=36,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            command=self.open_add_dialog,
        ).grid(row=0, column=1, rowspan=2, sticky="e")

        # ---- Search & Filter Controls ----
        self.search_bar = SearchBar(
            self,
            placeholder="Search description, invoice ref, notes, plate, category, or provider...",
            on_search=lambda _q: self.refresh(),
            on_clear=self._reset_filters,
        )
        self.search_bar.grid(row=1, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 8))

        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.grid(row=2, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 10))

        self.vehicle_filter = ctk.CTkOptionMenu(
            filters, values=["All Vehicles"], width=190, height=INPUT_HEIGHT, command=lambda _v: self.refresh()
        )
        self.vehicle_filter.grid(row=0, column=0, padx=(0, 8))

        self.category_filter = ctk.CTkOptionMenu(
            filters, values=["All Categories"], width=165, height=INPUT_HEIGHT, command=lambda _v: self.refresh()
        )
        self.category_filter.grid(row=0, column=1, padx=(0, 8))

        self.from_entry = ctk.CTkEntry(filters, width=120, height=INPUT_HEIGHT, placeholder_text="From YYYY-MM-DD")
        self.from_entry.grid(row=0, column=2, padx=(0, 6))
        self.from_entry.bind("<Return>", lambda _e: self.refresh())
        self.to_entry = ctk.CTkEntry(filters, width=120, height=INPUT_HEIGHT, placeholder_text="To YYYY-MM-DD")
        self.to_entry.grid(row=0, column=3, padx=(0, 8))
        self.to_entry.bind("<Return>", lambda _e: self.refresh())

        ctk.CTkButton(
            filters,
            text="Apply Filters",
            width=105,
            height=INPUT_HEIGHT,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self.refresh,
        ).grid(row=0, column=4)

        # ---- Data Table ----
        self.table = DataTable(
            self,
            columns=(
                ("date", "Date", 95, "center"),
                ("plate", "Plate", 90, "w"),
                ("category", "Category", 125, "w"),
                ("provider", "Provider", 125, "w"),
                ("odometer", "Odometer", 100, "e"),
                ("cost", "Cost", 95, "e"),
                ("invoice", "Invoice", 95, "w"),
                ("desc", "Description", 200, "w"),
            ),
            empty_message="No maintenance records found. Click '+ Log Service' to add one.",
            on_double_click=lambda r: self.open_edit_dialog(r),
        )
        self.table.grid(row=3, column=0, sticky="nsew", padx=PAD_PAGE, pady=(0, 10))

        # ---- Footer Actions ----
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=4, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, PAD_PAGE))
        actions.grid_columnconfigure(2, weight=1)

        ctk.CTkButton(
            actions,
            text="Edit Selected",
            width=120,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self.open_edit_dialog(),
        ).grid(row=0, column=0, padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Delete Selected",
            width=126,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            command=self._delete_selected,
        ).grid(row=0, column=1)

        self.summary_label = ctk.CTkLabel(
            actions, text="0 records | Total: $0.00", font=font(12, "bold"), text_color=COLORS["text_muted"]
        )
        self.summary_label.grid(row=0, column=2, sticky="e")

    def _reload_dropdowns(self) -> None:
        current_v = self.vehicle_filter.get()
        current_c = self.category_filter.get()

        self._vehicle_filter_map = {"All Vehicles": None}
        for v in self.app.vehicle_service.list_vehicles():
            self._vehicle_filter_map[v.display_name] = v.vehicle_id

        self._category_filter_map = {"All Categories": None}
        for c in self.app.lookup_service.list_categories():
            self._category_filter_map[c.name] = c.category_id

        self.vehicle_filter.configure(values=list(self._vehicle_filter_map.keys()))
        self.category_filter.configure(values=list(self._category_filter_map.keys()))
        self.vehicle_filter.set(current_v if current_v in self._vehicle_filter_map else "All Vehicles")
        self.category_filter.set(current_c if current_c in self._category_filter_map else "All Categories")

    def _reset_filters(self) -> None:
        self.vehicle_filter.set("All Vehicles")
        self.category_filter.set("All Categories")
        self.from_entry.delete(0, "end")
        self.to_entry.delete(0, "end")
        self.refresh()

    def refresh(self) -> None:
        self._reload_dropdowns()
        currency = self.app.settings_service.get("currency_symbol", "$")
        unit = self.app.settings_service.get("distance_unit", "km")

        try:
            records = self.app.maintenance_service.filter_records(
                vehicle_id=self._vehicle_filter_map.get(self.vehicle_filter.get()),
                category_id=self._category_filter_map.get(self.category_filter.get()),
                start_date=self.from_entry.get().strip() or None,
                end_date=self.to_entry.get().strip() or None,
                keyword=self.search_bar.get(),
            )
        except AppError as exc:
            show_error(str(exc), "Invalid Filter", parent=self)
            return

        rows = [
            (
                (
                    r.service_date,
                    r.plate_number or "",
                    r.category_name or "",
                    r.provider_name or "DIY",
                    f"{r.odometer_at_service:,} {unit}",
                    format_currency(r.cost, currency),
                    r.invoice_ref or "—",
                    truncate_preview(r.description, 42),
                ),
                r,
                None,
            )
            for r in records
        ]
        self.table.set_rows(rows)
        total_cost = sum(r.cost for r in records)
        label = "record" if len(records) == 1 else "records"
        self.summary_label.configure(
            text=f"{len(records)} {label} | Total: {format_currency(total_cost, currency)}"
        )

    def open_add_dialog(self, prefill: dict[str, Any] | None = None) -> None:
        if not self.app.vehicle_service.list_vehicles():
            show_warning("Please add a vehicle first before logging maintenance.", parent=self)
            return
        MaintenanceFormDialog(self, self.app, prefill=prefill)

    def open_edit_dialog(self, record: MaintenanceRecord | None = None) -> None:
        selected = record or self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a maintenance record first.", parent=self)
            return
        MaintenanceFormDialog(self, self.app, record=selected)

    def _delete_selected(self) -> None:
        selected: MaintenanceRecord | None = self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a maintenance record to delete.", parent=self)
            return
        if not ask_confirm(
            f"Delete service record on {selected.service_date} for {selected.plate_number}?",
            title="Confirm Delete",
            parent=self,
        ):
            return
        try:
            self.app.maintenance_service.delete_record(selected.record_id)
        except AppError as exc:
            show_error(str(exc), "Delete Error", parent=self)
            return
        self.app.notify_data_changed()
        show_success("Maintenance record deleted.", parent=self)

    def apply_theme(self) -> None:
        self.table.apply_theme()
