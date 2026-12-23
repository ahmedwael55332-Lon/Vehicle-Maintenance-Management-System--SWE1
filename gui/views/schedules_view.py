"""Maintenance Scheduling view (CRUD, urgency classification, milestones, complete flow)."""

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
from models.schedule import MaintenanceSchedule
from utils.exceptions import AppError
from utils.validators import SCHEDULE_STATUSES


class ScheduleFormDialog(BaseModalDialog):
    """Modal dialog for creating or editing a preventive maintenance schedule."""

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        app: Any,
        schedule: MaintenanceSchedule | None = None,
    ) -> None:
        self.app = app
        self.schedule = schedule
        title = "Edit Maintenance Schedule" if schedule else "Schedule Upcoming Maintenance"
        super().__init__(parent, title=title, width=580, height=620)

        vehicles = self.app.vehicle_service.list_vehicles()
        categories = self.app.lookup_service.list_categories()
        providers = self.app.lookup_service.list_providers()

        self._vehicle_map = {v.display_name: v.vehicle_id for v in vehicles}
        self._category_map = {c.name: c.category_id for c in categories}
        self._provider_map: dict[str, int | None] = {"None (Any Workshop)": None}
        for p in providers:
            self._provider_map[p.name] = p.provider_id

        self.add_field_label(0, 0, "Vehicle *", columnspan=2)
        self.vehicle_menu = ctk.CTkOptionMenu(
            self.body, values=list(self._vehicle_map.keys()) or ["No vehicles"], height=INPUT_HEIGHT
        )
        self.vehicle_menu.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14)

        self.add_field_label(2, 0, "Service Category *")
        self.add_field_label(2, 1, "Preferred Provider (Optional)")
        self.category_menu = ctk.CTkOptionMenu(
            self.body, values=list(self._category_map.keys()) or ["General"], height=INPUT_HEIGHT
        )
        self.category_menu.grid(row=3, column=0, sticky="ew", padx=(14, 7))
        self.provider_menu = ctk.CTkOptionMenu(
            self.body, values=list(self._provider_map.keys()), height=INPUT_HEIGHT
        )
        self.provider_menu.grid(row=3, column=1, sticky="ew", padx=(7, 14))

        self.add_field_label(4, 0, "Task Title *", columnspan=2)
        self.title_entry = ctk.CTkEntry(
            self.body, height=INPUT_HEIGHT, placeholder_text="e.g., 50,000 km Oil Change"
        )
        self.title_entry.grid(row=5, column=0, columnspan=2, sticky="ew", padx=14)

        unit = self.app.settings_service.get("distance_unit", "km")
        self.add_field_label(6, 0, "Due Date (YYYY-MM-DD)")
        self.add_field_label(6, 1, f"Due Odometer ({unit})")
        self.due_date_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="Optional if odometer set")
        self.due_date_entry.grid(row=7, column=0, sticky="ew", padx=(14, 7))
        self.due_odo_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="Optional if date set")
        self.due_odo_entry.grid(row=7, column=1, sticky="ew", padx=(7, 14))

        self.add_field_label(8, 0, "Repeat Every (Days, Optional)")
        self.add_field_label(8, 1, f"Repeat Every ({unit}, Optional)")
        self.interval_days_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., 180")
        self.interval_days_entry.grid(row=9, column=0, sticky="ew", padx=(14, 7))
        self.interval_km_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., 5000")
        self.interval_km_entry.grid(row=9, column=1, sticky="ew", padx=(7, 14))

        self.add_field_label(10, 0, "Notes (Optional)", columnspan=2)
        self.notes_box = ctk.CTkTextbox(self.body, height=85, font=font(12))
        self.notes_box.grid(row=11, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 10))

        self.status_menu: ctk.CTkOptionMenu | None = None
        if schedule is not None:
            self.add_field_label(12, 0, "Schedule Status", columnspan=2)
            self.status_menu = ctk.CTkOptionMenu(
                self.body, values=["Pending", "Cancelled"], height=INPUT_HEIGHT
            )
            self.status_menu.grid(row=13, column=0, sticky="ew", padx=(14, 7), pady=(0, 12))
            self.status_menu.set(
                schedule.schedule_status if schedule.schedule_status in ("Pending", "Cancelled") else "Pending"
            )

        if schedule is not None:
            id_to_v = {vid: label for label, vid in self._vehicle_map.items()}
            id_to_c = {cid: label for label, cid in self._category_map.items()}
            id_to_p = {pid: label for label, pid in self._provider_map.items() if pid is not None}
            if schedule.vehicle_id in id_to_v:
                self.vehicle_menu.set(id_to_v[schedule.vehicle_id])
            if schedule.category_id in id_to_c:
                self.category_menu.set(id_to_c[schedule.category_id])
            self.provider_menu.set(id_to_p.get(schedule.provider_id, "None (Any Workshop)"))
            self.title_entry.insert(0, schedule.title)
            if schedule.due_date:
                self.due_date_entry.insert(0, schedule.due_date)
            if schedule.due_odometer is not None:
                self.due_odo_entry.insert(0, str(schedule.due_odometer))
            if schedule.recurrence_interval_days is not None:
                self.interval_days_entry.insert(0, str(schedule.recurrence_interval_days))
            if schedule.recurrence_interval_km is not None:
                self.interval_km_entry.insert(0, str(schedule.recurrence_interval_km))
            if schedule.notes:
                self.notes_box.insert("1.0", schedule.notes)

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
            text="Save Changes" if schedule else "Create Schedule",
            width=140,
            height=36,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self._save,
        ).grid(row=0, column=2)

    def _save(self) -> None:
        vehicle_id = self._vehicle_map.get(self.vehicle_menu.get())
        category_id = self._category_map.get(self.category_menu.get())
        if vehicle_id is None or category_id is None:
            show_error("Please select a valid vehicle and category.", parent=self)
            return

        kwargs = {
            "vehicle_id": vehicle_id,
            "category_id": category_id,
            "provider_id": self._provider_map.get(self.provider_menu.get()),
            "title": self.title_entry.get(),
            "due_date": self.due_date_entry.get().strip() or None,
            "due_odometer": self.due_odo_entry.get().strip() or None,
            "recurrence_interval_days": self.interval_days_entry.get().strip() or None,
            "recurrence_interval_km": self.interval_km_entry.get().strip() or None,
            "notes": self.notes_box.get("1.0", "end").strip(),
        }

        try:
            if self.schedule is None:
                self.app.schedule_service.create_schedule(**kwargs)
                msg = "Maintenance schedule created successfully."
            else:
                target_status = (
                    self.status_menu.get()
                    if self.status_menu is not None
                    else self.schedule.schedule_status
                )
                self.app.schedule_service.update_schedule(
                    schedule_id=self.schedule.schedule_id,
                    schedule_status=target_status,
                    **kwargs,
                )
                msg = "Maintenance schedule updated successfully."
        except AppError as exc:
            show_error(str(exc), "Validation / Save Error", parent=self)
            return

        self.app.notify_data_changed()
        show_success(msg, parent=self.app)
        self.destroy()


class SchedulesView(ctk.CTkFrame):
    """Maintenance Scheduling screen with dynamic urgency tags and completion workflow."""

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
            header, text="Maintenance Scheduling", font=font(24, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Schedule preventive tasks by date or mileage and monitor overdue alerts",
            font=font(12),
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkButton(
            header,
            text="+ Schedule Task",
            height=36,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self.open_add_dialog,
        ).grid(row=0, column=1, rowspan=2, sticky="e")

        # ---- Filters ----
        self.search_bar = SearchBar(
            self,
            placeholder="Search task title, plate, category, provider, or notes...",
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

        self.status_filter = ctk.CTkOptionMenu(
            filters,
            values=["Pending", "All", *SCHEDULE_STATUSES[1:]],
            width=125,
            height=INPUT_HEIGHT,
            command=lambda _v: self.refresh(),
        )
        self.status_filter.set("Pending")
        self.status_filter.grid(row=0, column=1, padx=(0, 8))

        self.urgency_filter = ctk.CTkOptionMenu(
            filters,
            values=["All", "Overdue", "Due Soon", "Up to Date"],
            width=130,
            height=INPUT_HEIGHT,
            command=lambda _v: self.refresh(),
        )
        self.urgency_filter.set("All")
        self.urgency_filter.grid(row=0, column=2)

        # ---- Table ----
        self.table = DataTable(
            self,
            columns=(
                ("urgency", "Status", 95, "center"),
                ("plate", "Plate", 90, "w"),
                ("title", "Task Title", 175, "w"),
                ("category", "Category", 120, "w"),
                ("due_date", "Due Date", 95, "center"),
                ("due_odo", "Due Odometer", 110, "e"),
                ("repeat", "Recurrence", 115, "center"),
                ("provider", "Provider", 115, "w"),
            ),
            empty_message="No maintenance schedules match the current filter.",
            on_double_click=lambda s: self.open_edit_dialog(s),
        )
        self.table.grid(row=3, column=0, sticky="nsew", padx=PAD_PAGE, pady=(0, 10))

        # ---- Actions ----
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=4, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, PAD_PAGE))
        actions.grid_columnconfigure(5, weight=1)

        ctk.CTkButton(
            actions,
            text="Mark Completed",
            width=130,
            height=34,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            command=self._mark_completed,
        ).grid(row=0, column=0, padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Edit",
            width=80,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self.open_edit_dialog(),
        ).grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Project Future",
            width=116,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["info"],
            hover_color="#0369A1",
            command=self._project_milestones,
        ).grid(row=0, column=2, padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Cancel Task",
            width=102,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["warning"],
            hover_color=COLORS["warning_hover"],
            command=self._cancel_selected,
        ).grid(row=0, column=3, padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Delete",
            width=82,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            command=self._delete_selected,
        ).grid(row=0, column=4)

        self.count_label = ctk.CTkLabel(
            actions, text="0 schedules", font=font(12), text_color=COLORS["text_muted"]
        )
        self.count_label.grid(row=0, column=5, sticky="e")

    def _reload_dropdowns(self) -> None:
        current = self.vehicle_filter.get()
        self._vehicle_filter_map = {"All Vehicles": None}
        for v in self.app.vehicle_service.list_vehicles():
            self._vehicle_filter_map[v.display_name] = v.vehicle_id
        self.vehicle_filter.configure(values=list(self._vehicle_filter_map.keys()))
        self.vehicle_filter.set(current if current in self._vehicle_filter_map else "All Vehicles")

    def _reset_filters(self) -> None:
        self.vehicle_filter.set("All Vehicles")
        self.status_filter.set("Pending")
        self.urgency_filter.set("All")
        self.refresh()

    def refresh(self) -> None:
        self._reload_dropdowns()
        settings = self.app.settings_service.get_all()
        unit = settings.get("distance_unit", "km")
        due_days = int(settings.get("due_soon_days", 14))
        due_km = int(settings.get("due_soon_km", 500))

        schedules = self.app.schedule_service.list_schedules(
            vehicle_id=self._vehicle_filter_map.get(self.vehicle_filter.get()),
            schedule_status=self.status_filter.get(),
            urgency_filter=self.urgency_filter.get(),
            keyword=self.search_bar.get(),
            due_soon_days=due_days,
            due_soon_km=due_km,
        )

        rows = []
        for s in schedules:
            repeat_parts = []
            if s.recurrence_interval_days:
                repeat_parts.append(f"{s.recurrence_interval_days}d")
            if s.recurrence_interval_km:
                repeat_parts.append(f"{s.recurrence_interval_km:,}{unit}")
            repeat_text = " / ".join(repeat_parts) if repeat_parts else "One-time"

            rows.append(
                (
                    (
                        s.urgency_status or s.schedule_status,
                        s.plate_number or "",
                        s.title,
                        s.category_name or "",
                        s.due_date or "—",
                        f"{s.due_odometer:,} {unit}" if s.due_odometer is not None else "—",
                        repeat_text,
                        s.provider_name or "Any",
                    ),
                    s,
                    s.urgency_status,
                )
            )
        self.table.set_rows(rows)
        label = "schedule" if len(schedules) == 1 else "schedules"
        self.count_label.configure(text=f"{len(schedules)} {label}")

    def open_add_dialog(self) -> None:
        if not self.app.vehicle_service.list_vehicles():
            show_warning("Please add a vehicle first before scheduling maintenance.", parent=self)
            return
        ScheduleFormDialog(self, self.app)

    def open_edit_dialog(self, schedule: MaintenanceSchedule | None = None) -> None:
        selected = schedule or self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a schedule first.", parent=self)
            return
        if selected.schedule_status == "Completed":
            show_error("Completed schedules cannot be edited because they are linked to history.", parent=self)
            return
        ScheduleFormDialog(self, self.app, schedule=selected)

    def _mark_completed(self) -> None:
        selected: MaintenanceSchedule | None = self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a Pending schedule to complete.", parent=self)
            return
        try:
            prefill = self.app.maintenance_service.prepare_form_from_schedule(selected.schedule_id)
        except AppError as exc:
            show_error(str(exc), "Invalid Operation", parent=self)
            return
        self.app.open_log_maintenance_from_schedule(prefill)

    def _project_milestones(self) -> None:
        selected: MaintenanceSchedule | None = self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a recurring schedule to project future milestones.", parent=self)
            return
        milestones = self.app.schedule_service.project_recurring_milestones(selected, max_occurrences=5)
        if not milestones:
            show_warning(
                "This schedule is a one-time task with no recurrence interval set.",
                title="No Recurrence",
                parent=self,
            )
            return
        unit = self.app.settings_service.get("distance_unit", "km")
        lines = [f"Upcoming milestones for '{selected.title}' ({selected.plate_number}):\n"]
        for step, due_date, due_km in milestones:
            parts = []
            if due_date:
                parts.append(due_date)
            if due_km is not None:
                parts.append(f"{due_km:,} {unit}")
            lines.append(f"  {step}.  {'  |  '.join(parts)}")
        show_success("\n".join(lines), title="Projected Recurring Milestones", parent=self)

    def _cancel_selected(self) -> None:
        selected: MaintenanceSchedule | None = self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a schedule to cancel.", parent=self)
            return
        if not ask_confirm(f"Cancel schedule '{selected.title}'?", title="Confirm Cancel", parent=self):
            return
        try:
            self.app.schedule_service.cancel_schedule(selected.schedule_id)
        except AppError as exc:
            show_error(str(exc), "Cannot Cancel Schedule", parent=self)
            return
        self.app.notify_data_changed()
        show_success("Schedule marked as Cancelled.", parent=self)

    def _delete_selected(self) -> None:
        selected: MaintenanceSchedule | None = self.table.get_selected_payload()
        if selected is None:
            show_warning("Please select a schedule to delete.", parent=self)
            return
        if not ask_confirm(f"Permanently delete schedule '{selected.title}'?", title="Confirm Delete", parent=self):
            return
        try:
            self.app.schedule_service.delete_schedule(selected.schedule_id)
        except AppError as exc:
            show_error(str(exc), "Delete Error", parent=self)
            return
        self.app.notify_data_changed()
        show_success("Schedule deleted.", parent=self)

    def apply_theme(self) -> None:
        self.table.apply_theme()
