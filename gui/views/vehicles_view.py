"""Vehicles Management view (CRUD, search, status filter, quick odometer, history jump)."""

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
from models.vehicle import Vehicle
from utils.exceptions import AppError
from utils.validators import FUEL_TYPES, VEHICLE_STATUSES


class VehicleFormDialog(BaseModalDialog):
    """Modal dialog for adding or editing a vehicle profile."""

    def __init__(self, parent: ctk.CTkBaseClass, app: Any, vehicle: Vehicle | None = None) -> None:
        self.app = app
        self.vehicle = vehicle
        title = "Edit Vehicle" if vehicle else "Add New Vehicle"
        super().__init__(parent, title=title, width=560, height=580)

        self.add_field_label(0, 0, "Plate Number *")
        self.add_field_label(0, 1, "Model Year *")
        self.plate_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., ABC-123")
        self.plate_entry.grid(row=1, column=0, sticky="ew", padx=(14, 7))
        self.year_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., 2022")
        self.year_entry.grid(row=1, column=1, sticky="ew", padx=(7, 14))

        self.add_field_label(2, 0, "Make *")
        self.add_field_label(2, 1, "Model *")
        self.make_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., Toyota")
        self.make_entry.grid(row=3, column=0, sticky="ew", padx=(14, 7))
        self.model_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., Corolla")
        self.model_entry.grid(row=3, column=1, sticky="ew", padx=(7, 14))

        self.add_field_label(4, 0, "Fuel Type *")
        self.add_field_label(4, 1, "Status *")
        self.fuel_menu = ctk.CTkOptionMenu(self.body, values=list(FUEL_TYPES), height=INPUT_HEIGHT)
        self.fuel_menu.grid(row=5, column=0, sticky="ew", padx=(14, 7))
        self.status_menu = ctk.CTkOptionMenu(self.body, values=list(VEHICLE_STATUSES), height=INPUT_HEIGHT)
        self.status_menu.grid(row=5, column=1, sticky="ew", padx=(7, 14))

        unit = self.app.settings_service.get("distance_unit", "km")
        self.add_field_label(6, 0, f"Current Odometer ({unit}) *")
        self.add_field_label(6, 1, "VIN (Optional)")
        self.odometer_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., 45000")
        self.odometer_entry.grid(row=7, column=0, sticky="ew", padx=(14, 7))
        self.vin_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="Optional unique VIN")
        self.vin_entry.grid(row=7, column=1, sticky="ew", padx=(7, 14))

        self.allow_decrease_var = ctk.BooleanVar(value=False)
        if vehicle is not None:
            ctk.CTkCheckBox(
                self.body,
                text="Allow odometer correction below current reading",
                variable=self.allow_decrease_var,
                font=font(11),
            ).grid(row=8, column=0, columnspan=2, sticky="w", padx=14, pady=(8, 0))

        self.add_field_label(9, 0, "Notes (Optional)", columnspan=2)
        self.notes_box = ctk.CTkTextbox(self.body, height=90, font=font(12))
        self.notes_box.grid(row=10, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 14))

        if vehicle is not None:
            self.plate_entry.insert(0, vehicle.plate_number)
            self.year_entry.insert(0, str(vehicle.year))
            self.make_entry.insert(0, vehicle.make)
            self.model_entry.insert(0, vehicle.model)
            self.fuel_menu.set(vehicle.fuel_type)
            self.status_menu.set(vehicle.status)
            self.odometer_entry.insert(0, str(vehicle.current_odometer))
            if vehicle.vin:
                self.vin_entry.insert(0, vehicle.vin)
            if vehicle.notes:
                self.notes_box.insert("1.0", vehicle.notes)
        else:
            self.odometer_entry.insert(0, "0")
            self.fuel_menu.set("Gasoline")
            self.status_menu.set("Active")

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
            text="Save Changes" if vehicle else "Add Vehicle",
            width=130,
            height=36,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self._save,
        ).grid(row=0, column=2)

    def _save(self) -> None:
        plate = self.plate_entry.get()
        year = self.year_entry.get()
        make = self.make_entry.get()
        model = self.model_entry.get()
        fuel = self.fuel_menu.get()
        status = self.status_menu.get()
        odometer = self.odometer_entry.get()
        vin = self.vin_entry.get()
        notes = self.notes_box.get("1.0", "end").strip()

        try:
            if self.vehicle is None:
                saved = self.app.vehicle_service.add_vehicle(
                    plate_number=plate,
                    make=make,
                    model=model,
                    year=year,
                    fuel_type=fuel,
                    current_odometer=odometer,
                    status=status,
                    vin=vin,
                    notes=notes,
                )
                msg = f"Vehicle '{saved.plate_number}' added successfully."
            else:
                saved = self.app.vehicle_service.update_vehicle(
                    vehicle_id=self.vehicle.vehicle_id,
                    plate_number=plate,
                    make=make,
                    model=model,
                    year=year,
                    fuel_type=fuel,
                    current_odometer=odometer,
                    status=status,
                    vin=vin,
                    notes=notes,
                    allow_odometer_decrease=self.allow_decrease_var.get(),
                )
                msg = f"Vehicle '{saved.plate_number}' updated successfully."
        except AppError as exc:
            show_error(str(exc), "Validation / Save Error", parent=self)
            return

        self.app.notify_data_changed()
        show_success(msg, parent=self.app)
        self.destroy()


class VehiclesView(ctk.CTkFrame):
    """Vehicle Management screen with live search, status filtering, and CRUD actions."""

    def __init__(self, master: ctk.CTkBaseClass, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # ---- Header ----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=PAD_PAGE, pady=(PAD_PAGE, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="Vehicles", font=font(24, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Manage registered vehicles, odometer readings, and lifecycle status",
            font=font(12),
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkButton(
            header,
            text="+ Add Vehicle",
            height=36,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self.open_add_dialog,
        ).grid(row=0, column=1, rowspan=2, sticky="e")

        # ---- Filter Toolbar ----
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=1, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 10))
        toolbar.grid_columnconfigure(0, weight=1)

        self.search_bar = SearchBar(
            toolbar,
            placeholder="Search by plate, make, model, year, or VIN...",
            on_search=lambda _q: self.refresh(),
            on_clear=self._reset_filters,
        )
        self.search_bar.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        ctk.CTkLabel(toolbar, text="Status:", font=font(12), text_color=COLORS["text_muted"]).grid(
            row=0, column=1, padx=(0, 6)
        )
        self.status_filter = ctk.CTkOptionMenu(
            toolbar,
            values=["All", *VEHICLE_STATUSES],
            width=120,
            height=INPUT_HEIGHT,
            command=lambda _v: self.refresh(),
        )
        self.status_filter.set("All")
        self.status_filter.grid(row=0, column=2)

        # ---- Table ----
        self.table = DataTable(
            self,
            columns=(
                ("plate", "Plate Number", 120, "w"),
                ("make", "Make", 110, "w"),
                ("model", "Model", 120, "w"),
                ("year", "Year", 70, "center"),
                ("fuel", "Fuel Type", 95, "center"),
                ("odometer", "Odometer", 115, "e"),
                ("status", "Status", 90, "center"),
                ("vin", "VIN", 150, "w"),
            ),
            empty_message="No vehicles found. Click '+ Add Vehicle' to register your first vehicle.",
            on_double_click=lambda v: self.open_edit_dialog(v),
        )
        self.table.grid(row=2, column=0, sticky="nsew", padx=PAD_PAGE, pady=(0, 10))

        # ---- Action Bar ----
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=3, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, PAD_PAGE))
        actions.grid_columnconfigure(4, weight=1)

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
            text="Update Odometer",
            width=136,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["secondary_hover"],
            text_color=COLORS["secondary_text"],
            command=self._quick_odometer_update,
        ).grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="View History",
            width=116,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["info"],
            hover_color="#0369A1",
            command=self._jump_to_history,
        ).grid(row=0, column=2, padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Delete Selected",
            width=126,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            command=self._delete_selected,
        ).grid(row=0, column=3)

        self.count_label = ctk.CTkLabel(
            actions, text="0 vehicles", font=font(12), text_color=COLORS["text_muted"]
        )
        self.count_label.grid(row=0, column=4, sticky="e")

    def _reset_filters(self) -> None:
        self.status_filter.set("All")
        self.refresh()

    def refresh(self) -> None:
        unit = self.app.settings_service.get("distance_unit", "km")
        query = self.search_bar.get()
        status = self.status_filter.get()
        vehicles = self.app.vehicle_service.search_vehicles(query_text=query, status=status)

        rows = [
            (
                (
                    v.plate_number,
                    v.make,
                    v.model,
                    v.year,
                    v.fuel_type,
                    f"{v.current_odometer:,} {unit}",
                    v.status,
                    v.vin or "—",
                ),
                v,
                v.status if v.status != "Active" else None,
            )
            for v in vehicles
        ]
        empty_msg = (
            "No vehicles match your search or status filter."
            if query or status != "All"
            else "No vehicles found. Click '+ Add Vehicle' to register your first vehicle."
        )
        self.table.set_rows(rows, empty_message=empty_msg)
        suffix = "vehicle" if len(vehicles) == 1 else "vehicles"
        self.count_label.configure(text=f"{len(vehicles)} {suffix}")

    def open_add_dialog(self) -> None:
        VehicleFormDialog(self, self.app)

    def open_edit_dialog(self, vehicle: Vehicle | None = None) -> None:
        selected = vehicle or self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a vehicle first.", parent=self)
            return
        VehicleFormDialog(self, self.app, vehicle=selected)

    def _quick_odometer_update(self) -> None:
        selected: Vehicle | None = self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a vehicle to update its odometer.", parent=self)
            return
        unit = self.app.settings_service.get("distance_unit", "km")
        dialog = ctk.CTkInputDialog(
            text=f"Enter new odometer reading for {selected.plate_number} "
                 f"(current: {selected.current_odometer:,} {unit}):",
            title="Quick Odometer Update",
        )
        new_value = dialog.get_input()
        if new_value is None:
            return
        try:
            self.app.vehicle_service.quick_update_odometer(selected.vehicle_id, new_value)
        except AppError as exc:
            show_error(str(exc), "Invalid Odometer", parent=self)
            return
        self.app.notify_data_changed()
        show_success(f"Odometer updated for {selected.plate_number}.", parent=self)

    def _jump_to_history(self) -> None:
        selected: Vehicle | None = self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a vehicle to view its service history.", parent=self)
            return
        self.app.open_vehicle_history(selected.vehicle_id)

    def _delete_selected(self) -> None:
        selected: Vehicle | None = self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a vehicle to delete.", parent=self)
            return
        if not ask_confirm(
            f"Delete vehicle '{selected.display_name}'?\n\n"
            "Note: Vehicles with existing service history cannot be deleted.",
            title="Confirm Delete",
            parent=self,
        ):
            return
        try:
            self.app.vehicle_service.delete_vehicle(selected.vehicle_id)
        except AppError as exc:
            show_error(str(exc), "Cannot Delete Vehicle", parent=self)
            return
        self.app.notify_data_changed()
        show_success(f"Vehicle '{selected.plate_number}' deleted.", parent=self)

    def apply_theme(self) -> None:
        self.table.apply_theme()
