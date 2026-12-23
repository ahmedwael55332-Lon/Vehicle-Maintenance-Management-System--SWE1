"""Reusable search input bar with Enter-key support and quick Reset button."""

from typing import Callable
import customtkinter as ctk

from gui.theme import BTN_RADIUS, COLORS, INPUT_HEIGHT, font


class SearchBar(ctk.CTkFrame):
    """Compact horizontal search input paired with Search and Clear buttons."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        placeholder: str = "Search...",
        on_search: Callable[[str], None] | None = None,
        on_clear: Callable[[], None] | None = None,
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self._on_search = on_search
        self._on_clear = on_clear
        self.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            height=INPUT_HEIGHT,
            font=font(12),
            corner_radius=BTN_RADIUS,
        )
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.entry.bind("<Return>", lambda _event: self._trigger_search())

        self.search_btn = ctk.CTkButton(
            self,
            text="Search",
            width=78,
            height=INPUT_HEIGHT,
            corner_radius=BTN_RADIUS,
            font=font(12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self._trigger_search,
        )
        self.search_btn.grid(row=0, column=1, padx=(0, 6))

        self.clear_btn = ctk.CTkButton(
            self,
            text="Reset",
            width=66,
            height=INPUT_HEIGHT,
            corner_radius=BTN_RADIUS,
            font=font(12),
            fg_color=COLORS["secondary"],
            hover_color=COLORS["secondary_hover"],
            text_color=COLORS["secondary_text"],
            command=self._trigger_clear,
        )
        self.clear_btn.grid(row=0, column=2)

    def get(self) -> str:
        return self.entry.get().strip()

    def clear(self) -> None:
        self.entry.delete(0, "end")

    def _trigger_search(self) -> None:
        if self._on_search is not None:
            self._on_search(self.get())

    def _trigger_clear(self) -> None:
        self.clear()
        if self._on_clear is not None:
            self._on_clear()
