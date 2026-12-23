"""Minimal summary metric cell for Dashboard, History, and Expenses views."""

import customtkinter as ctk

from gui.theme import COLORS, font


class StatCard(ctk.CTkFrame):
    """Simple, flat metric readout with title, value, and optional short note."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        title: str,
        value: str = "0",
        subtitle: str = "",
        accent_color: str | None = None,
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface"],
            corner_radius=4,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self.grid_columnconfigure(0, weight=1)
        display_title = title.title() if title.isupper() and len(title) > 3 else title

        self._title_label = ctk.CTkLabel(
            self,
            text=display_title,
            font=font(11),
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self._title_label.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 0))

        self._value_label = ctk.CTkLabel(
            self,
            text=value,
            font=font(20, "bold"),
            text_color=accent_color or COLORS["text"],
            anchor="w",
        )
        self._value_label.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 10))

        # Keep attribute for callers/tests without cluttering the layout visually.
        self._subtitle_label = ctk.CTkLabel(
            self,
            text=subtitle,
            font=font(10),
            text_color=COLORS["text_muted"],
            anchor="w",
        )

    def update_data(
        self,
        value: str,
        subtitle: str | None = None,
        accent_color: str | None = None,
    ) -> None:
        """Update displayed metric text dynamically."""
        self._value_label.configure(text=value)
        if subtitle is not None:
            self._subtitle_label.configure(text=subtitle)
        if accent_color is not None:
            self._value_label.configure(text_color=accent_color)
