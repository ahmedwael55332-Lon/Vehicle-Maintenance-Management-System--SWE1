"""Settings & Lookup Management view (JSON preferences, custom categories, service providers)."""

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
from gui.theme import BTN_RADIUS, COLORS, CORNER_RADIUS, INPUT_HEIGHT, PAD_CARD, PAD_PAGE, font
from models.category import ServiceCategory
from models.provider import ServiceProvider
from services.settings_service import (
    ALLOWED_APPEARANCE_MODES,
    ALLOWED_DISTANCE_UNITS,
)
from utils.exceptions import AppError


class CategoryFormDialog(BaseModalDialog):
    """Modal form for adding or editing a service category."""

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        app: Any,
        category: ServiceCategory | None = None,
    ) -> None:
        self.app = app
        self.category = category
        title = "Edit Service Category" if category else "Add Service Category"
        super().__init__(parent, title=title, width=460, height=340)

        self.add_field_label(0, 0, "Category Name *", columnspan=2)
        self.name_entry = ctk.CTkEntry(
            self.body, height=INPUT_HEIGHT, placeholder_text="e.g., Suspension & Alignment"
        )
        self.name_entry.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14)

        self.add_field_label(2, 0, "Description (Optional)", columnspan=2)
        self.desc_box = ctk.CTkTextbox(self.body, height=90, font=font(12))
        self.desc_box.grid(row=3, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 12))

        if category is not None:
            self.name_entry.insert(0, category.name)
            if category.description:
                self.desc_box.insert("1.0", category.description)

        self.footer.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(
            self.footer,
            text="Cancel",
            width=96,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["secondary_hover"],
            text_color=COLORS["secondary_text"],
            command=self.destroy,
        ).grid(row=0, column=1, padx=(0, 8))
        ctk.CTkButton(
            self.footer,
            text="Save Changes" if category else "Add Category",
            width=126,
            height=34,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            command=self._save,
        ).grid(row=0, column=2)

    def _save(self) -> None:
        name = self.name_entry.get()
        description = self.desc_box.get("1.0", "end").strip()
        try:
            if self.category is None:
                saved = self.app.lookup_service.add_category(name, description=description)
                msg = f"Category '{saved.name}' added."
            else:
                saved = self.app.lookup_service.update_category(
                    self.category.category_id, name, description=description
                )
                msg = f"Category '{saved.name}' updated."
        except AppError as exc:
            show_error(str(exc), "Validation / Save Error", parent=self)
            return

        self.app.notify_data_changed()
        show_success(msg, parent=self.app)
        self.destroy()


class ProviderFormDialog(BaseModalDialog):
    """Modal form for adding or editing a service provider / workshop."""

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        app: Any,
        provider: ServiceProvider | None = None,
    ) -> None:
        self.app = app
        self.provider = provider
        title = "Edit Service Provider" if provider else "Add Service Provider"
        super().__init__(parent, title=title, width=500, height=440)

        self.add_field_label(0, 0, "Workshop / Provider Name *", columnspan=2)
        self.name_entry = ctk.CTkEntry(
            self.body, height=INPUT_HEIGHT, placeholder_text="e.g., City Auto Care"
        )
        self.name_entry.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14)

        self.add_field_label(2, 0, "Phone (Optional)")
        self.add_field_label(2, 1, "Address (Optional)")
        self.phone_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="e.g., 555-0101")
        self.phone_entry.grid(row=3, column=0, sticky="ew", padx=(14, 7))
        self.address_entry = ctk.CTkEntry(self.body, height=INPUT_HEIGHT, placeholder_text="Street / City")
        self.address_entry.grid(row=3, column=1, sticky="ew", padx=(7, 14))

        self.add_field_label(4, 0, "Notes (Optional)", columnspan=2)
        self.notes_box = ctk.CTkTextbox(self.body, height=90, font=font(12))
        self.notes_box.grid(row=5, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 12))

        if provider is not None:
            self.name_entry.insert(0, provider.name)
            if provider.phone:
                self.phone_entry.insert(0, provider.phone)
            if provider.address:
                self.address_entry.insert(0, provider.address)
            if provider.notes:
                self.notes_box.insert("1.0", provider.notes)

        self.footer.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(
            self.footer,
            text="Cancel",
            width=96,
            height=34,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["secondary_hover"],
            text_color=COLORS["secondary_text"],
            command=self.destroy,
        ).grid(row=0, column=1, padx=(0, 8))
        ctk.CTkButton(
            self.footer,
            text="Save Changes" if provider else "Add Provider",
            width=126,
            height=34,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            command=self._save,
        ).grid(row=0, column=2)

    def _save(self) -> None:
        name = self.name_entry.get()
        phone = self.phone_entry.get()
        address = self.address_entry.get()
        notes = self.notes_box.get("1.0", "end").strip()
        try:
            if self.provider is None:
                saved = self.app.lookup_service.add_provider(
                    name, phone=phone, address=address, notes=notes
                )
                msg = f"Provider '{saved.name}' added."
            else:
                saved = self.app.lookup_service.update_provider(
                    self.provider.provider_id,
                    name,
                    phone=phone,
                    address=address,
                    notes=notes,
                )
                msg = f"Provider '{saved.name}' updated."
        except AppError as exc:
            show_error(str(exc), "Validation / Save Error", parent=self)
            return

        self.app.notify_data_changed()
        show_success(msg, parent=self.app)
        self.destroy()


class SettingsView(ctk.CTkFrame):
    """Manage persisted JSON app preferences, service categories, and workshop providers."""

    def __init__(self, master: ctk.CTkBaseClass, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=PAD_PAGE, pady=(PAD_PAGE, 10))
        ctk.CTkLabel(
            header, text="Settings & Lookups", font=font(24, "bold"), text_color=COLORS["text"]
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Configure alert thresholds, theme preferences, service categories, and workshops",
            font=font(12),
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # ---- Preferences Card ----
        prefs = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=CORNER_RADIUS,
            border_width=1,
            border_color=COLORS["border"],
        )
        prefs.grid(row=1, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, 12))
        for col in range(5):
            prefs.grid_columnconfigure(col, weight=1)

        ctk.CTkLabel(prefs, text="Currency Symbol", font=font(11, "bold"), text_color=COLORS["text_muted"]).grid(
            row=0, column=0, sticky="w", padx=(PAD_CARD, 6), pady=(12, 2)
        )
        ctk.CTkLabel(prefs, text="Distance Unit", font=font(11, "bold"), text_color=COLORS["text_muted"]).grid(
            row=0, column=1, sticky="w", padx=6, pady=(12, 2)
        )
        ctk.CTkLabel(prefs, text="Due-Soon Days", font=font(11, "bold"), text_color=COLORS["text_muted"]).grid(
            row=0, column=2, sticky="w", padx=6, pady=(12, 2)
        )
        ctk.CTkLabel(prefs, text="Due-Soon Distance", font=font(11, "bold"), text_color=COLORS["text_muted"]).grid(
            row=0, column=3, sticky="w", padx=6, pady=(12, 2)
        )
        ctk.CTkLabel(prefs, text="Appearance", font=font(11, "bold"), text_color=COLORS["text_muted"]).grid(
            row=0, column=4, sticky="w", padx=(6, PAD_CARD), pady=(12, 2)
        )

        self.currency_entry = ctk.CTkEntry(prefs, height=INPUT_HEIGHT)
        self.currency_entry.grid(row=1, column=0, sticky="ew", padx=(PAD_CARD, 6), pady=(0, 12))
        self.unit_menu = ctk.CTkOptionMenu(prefs, values=list(ALLOWED_DISTANCE_UNITS), height=INPUT_HEIGHT)
        self.unit_menu.grid(row=1, column=1, sticky="ew", padx=6, pady=(0, 12))
        self.days_entry = ctk.CTkEntry(prefs, height=INPUT_HEIGHT)
        self.days_entry.grid(row=1, column=2, sticky="ew", padx=6, pady=(0, 12))
        self.km_entry = ctk.CTkEntry(prefs, height=INPUT_HEIGHT)
        self.km_entry.grid(row=1, column=3, sticky="ew", padx=6, pady=(0, 12))
        self.theme_menu = ctk.CTkOptionMenu(prefs, values=list(ALLOWED_APPEARANCE_MODES), height=INPUT_HEIGHT)
        self.theme_menu.grid(row=1, column=4, sticky="ew", padx=(6, PAD_CARD), pady=(0, 12))

        ctk.CTkButton(
            prefs,
            text="Save Preferences",
            width=145,
            height=34,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self._save_preferences,
        ).grid(row=2, column=4, sticky="e", padx=(6, PAD_CARD), pady=(0, 12))

        # ---- Categories & Providers Split ----
        lookups = ctk.CTkFrame(self, fg_color="transparent")
        lookups.grid(row=2, column=0, sticky="nsew", padx=PAD_PAGE, pady=(0, 12))
        lookups.grid_columnconfigure(0, weight=1, uniform="lk")
        lookups.grid_columnconfigure(1, weight=1, uniform="lk")
        lookups.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(lookups, text="Service Categories", font=font(14, "bold"), text_color=COLORS["text"]).grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        self.cat_table = DataTable(
            lookups,
            columns=(("name", "Category", 160, "w"), ("type", "Type", 80, "center"), ("desc", "Description", 180, "w")),
            empty_message="No categories found.",
            on_double_click=lambda c: self._edit_category(c),
            height=7,
        )
        self.cat_table.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 8))

        cat_btns = ctk.CTkFrame(lookups, fg_color="transparent")
        cat_btns.grid(row=2, column=0, sticky="w")
        ctk.CTkButton(
            cat_btns,
            text="+ Add Category",
            height=32,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            command=self._add_category,
        ).grid(row=0, column=0, padx=(0, 6))
        ctk.CTkButton(
            cat_btns,
            text="Edit Selected",
            height=32,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self._edit_category(),
        ).grid(row=0, column=1, padx=(0, 6))
        ctk.CTkButton(
            cat_btns,
            text="Delete Selected",
            height=32,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            command=self._delete_category,
        ).grid(row=0, column=2)

        ctk.CTkLabel(lookups, text="Service Providers / Workshops", font=font(14, "bold"), text_color=COLORS["text"]).grid(
            row=0, column=1, sticky="w", padx=(8, 0), pady=(0, 6)
        )
        self.prov_table = DataTable(
            lookups,
            columns=(("name", "Workshop Name", 160, "w"), ("phone", "Phone", 110, "w"), ("addr", "Address", 150, "w")),
            empty_message="No workshops saved yet.",
            on_double_click=lambda p: self._edit_provider(p),
            height=7,
        )
        self.prov_table.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 8))

        prov_btns = ctk.CTkFrame(lookups, fg_color="transparent")
        prov_btns.grid(row=2, column=1, sticky="w", padx=(8, 0))
        ctk.CTkButton(
            prov_btns,
            text="+ Add Provider",
            height=32,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            command=self._add_provider,
        ).grid(row=0, column=0, padx=(0, 6))
        ctk.CTkButton(
            prov_btns,
            text="Edit Selected",
            height=32,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self._edit_provider(),
        ).grid(row=0, column=1, padx=(0, 6))
        ctk.CTkButton(
            prov_btns,
            text="Delete Selected",
            height=32,
            corner_radius=BTN_RADIUS,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            command=self._delete_provider,
        ).grid(row=0, column=2)

        # ---- Sample / Demo Database Controls ----
        sample_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=CORNER_RADIUS,
            border_width=1,
            border_color=COLORS["border"],
        )
        sample_card.grid(row=3, column=0, sticky="ew", padx=PAD_PAGE, pady=(0, PAD_PAGE))
        sample_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            sample_card,
            text="Sample Database (Fictional Demo Data)",
            font=font(13, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=PAD_CARD, pady=(10, 2))

        ctk.CTkLabel(
            sample_card,
            text=(
                "Sample records are fictional and marked with DEMO- plates, (Sample) workshops, "
                "SMP- invoices, and [SAMPLE] notes. 'Load Sample Data' safely adds missing demo rows "
                "without touching your own records."
            ),
            font=font(11),
            text_color=COLORS["text_muted"],
            anchor="w",
            wraplength=680,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=PAD_CARD, pady=(0, 10))

        sample_btns = ctk.CTkFrame(sample_card, fg_color="transparent")
        sample_btns.grid(row=0, column=1, rowspan=2, sticky="e", padx=PAD_CARD, pady=10)

        ctk.CTkButton(
            sample_btns,
            text="Load Sample Data",
            width=142,
            height=34,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["info"],
            hover_color="#0369A1",
            command=self._load_sample_data,
        ).grid(row=0, column=0, padx=(0, 8))

        ctk.CTkButton(
            sample_btns,
            text="Reset to Sample Data",
            width=158,
            height=34,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["warning"],
            hover_color=COLORS["warning_hover"],
            command=self._reset_sample_data,
        ).grid(row=0, column=1)

    def refresh(self) -> None:
        settings = self.app.settings_service.get_all()
        self.currency_entry.delete(0, "end")
        self.currency_entry.insert(0, str(settings.get("currency_symbol", "$")))
        self.unit_menu.set(str(settings.get("distance_unit", "km")))
        self.days_entry.delete(0, "end")
        self.days_entry.insert(0, str(settings.get("due_soon_days", 14)))
        self.km_entry.delete(0, "end")
        self.km_entry.insert(0, str(settings.get("due_soon_km", 500)))
        self.theme_menu.set(str(settings.get("appearance_mode", "System")))

        categories = self.app.lookup_service.list_categories()
        self.cat_table.set_rows(
            [
                ((c.name, "Default" if c.is_default else "Custom", c.description or "—"), c, None)
                for c in categories
            ]
        )

        providers = self.app.lookup_service.list_providers()
        self.prov_table.set_rows(
            [((p.name, p.phone or "—", p.address or "—"), p, None) for p in providers]
        )

    def _save_preferences(self) -> None:
        try:
            updated = self.app.settings_service.update(
                {
                    "currency_symbol": self.currency_entry.get(),
                    "distance_unit": self.unit_menu.get(),
                    "due_soon_days": self.days_entry.get(),
                    "due_soon_km": self.km_entry.get(),
                    "appearance_mode": self.theme_menu.get(),
                }
            )
        except AppError as exc:
            show_error(str(exc), "Invalid Settings", parent=self)
            return

        ctk.set_appearance_mode(updated["appearance_mode"])
        self.app.apply_theme_to_all_views()
        self.app.notify_data_changed()
        show_success("Preferences saved to data/settings.json.", parent=self)

    def _add_category(self) -> None:
        CategoryFormDialog(self, self.app)

    def _edit_category(self, category: ServiceCategory | None = None) -> None:
        selected = category or self.cat_table.get_selected_payload()
        if selected is None:
            show_warning("Please select a category to edit.", parent=self)
            return
        CategoryFormDialog(self, self.app, category=selected)

    def _delete_category(self) -> None:
        selected = self.cat_table.get_selected_payload()
        if selected is None:
            show_warning("Please select a category to delete.", parent=self)
            return
        if not ask_confirm(f"Delete category '{selected.name}'?", title="Confirm Delete", parent=self):
            return
        try:
            self.app.lookup_service.delete_category(selected.category_id)
        except AppError as exc:
            show_error(str(exc), "Cannot Delete Category", parent=self)
            return
        self.app.notify_data_changed()
        show_success(f"Category '{selected.name}' deleted.", parent=self)

    def _add_provider(self) -> None:
        ProviderFormDialog(self, self.app)

    def _edit_provider(self, provider: ServiceProvider | None = None) -> None:
        selected = provider or self.prov_table.get_selected_payload()
        if selected is None:
            show_warning("Please select a service provider to edit.", parent=self)
            return
        ProviderFormDialog(self, self.app, provider=selected)

    def _delete_provider(self) -> None:
        selected = self.prov_table.get_selected_payload()
        if selected is None:
            show_warning("Please select a service provider to delete.", parent=self)
            return
        if not ask_confirm(
            f"Delete provider '{selected.name}'?\n(Existing service records will be preserved.)",
            title="Confirm Delete",
            parent=self,
        ):
            return
        try:
            self.app.lookup_service.delete_provider(selected.provider_id)
        except AppError as exc:
            show_error(str(exc), "Delete Error", parent=self)
            return
        self.app.notify_data_changed()
        show_success(f"Provider '{selected.name}' deleted.", parent=self)

    def _load_sample_data(self) -> None:
        if self.app.sample_data_service is None:
            show_error("Sample data service is not available.", parent=self)
            return
        try:
            result = self.app.sample_data_service.load_sample_data()
        except AppError as exc:
            show_error(str(exc), "Sample Data Error", parent=self)
            return

        self.app.notify_data_changed()
        if not result["seeded"]:
            show_success(
                "All fictional sample records are already present.\n"
                "No duplicate rows were inserted.",
                title="Sample Data Ready",
                parent=self,
            )
            return
        show_success(
            f"Sample data loaded safely (existing records preserved):\n"
            f"• +{result['vehicles_added']} vehicles\n"
            f"• +{result['providers_added']} providers\n"
            f"• +{result['schedules_added']} schedules\n"
            f"• +{result['records_added']} maintenance records",
            title="Sample Data Loaded",
            parent=self,
        )

    def _reset_sample_data(self) -> None:
        if self.app.sample_data_service is None:
            show_error("Sample data service is not available.", parent=self)
            return
        if not ask_confirm(
            "Reset the entire database to fresh fictional sample data?\n\n"
            "WARNING: All current vehicles, schedules, maintenance records, custom categories, "
            "and providers will be permanently replaced.",
            title="Confirm Database Reset",
            parent=self,
        ):
            return
        try:
            result = self.app.sample_data_service.reset_to_sample_data()
        except AppError as exc:
            show_error(str(exc), "Reset Failed", parent=self)
            return

        self.app.notify_data_changed()
        show_success(
            f"Database reset to fresh sample data:\n"
            f"• {result['vehicles_added']} sample vehicles\n"
            f"• {result['providers_added']} sample providers\n"
            f"• {result['schedules_added']} sample schedules\n"
            f"• {result['records_added']} sample maintenance records",
            title="Sample Database Reset",
            parent=self,
        )

    def apply_theme(self) -> None:
        self.cat_table.apply_theme()
        self.prov_table.apply_theme()
