"""Reusable scrollable data table wrapping ttk.Treeview with CustomTkinter styling."""

from tkinter import ttk
from typing import Any, Callable, Sequence
import customtkinter as ctk

from gui.theme import COLORS, CORNER_RADIUS, FONT_FAMILY, ROW_STATUS_COLORS, font


class DataTable(ctk.CTkFrame):
    """Styled table supporting selection, double-click, empty-state hint, and status row tags."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        columns: Sequence[tuple[str, str, int, str]],
        empty_message: str = "No records found.",
        on_select: Callable[[Any], None] | None = None,
        on_double_click: Callable[[Any], None] | None = None,
        height: int = 12,
        **kwargs,
    ) -> None:
        """
        Parameters
        ----------
        columns:
            Sequence of (column_id, heading_text, min_width, anchor) tuples.
        """
        super().__init__(
            master,
            fg_color=COLORS["surface"],
            corner_radius=CORNER_RADIUS,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self._columns = list(columns)
        self._empty_message = empty_message
        self._on_select = on_select
        self._on_double_click = on_double_click
        self._row_payloads: dict[str, Any] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        col_ids = [col[0] for col in self._columns]
        self._style_name = f"VMMS_{id(self)}.Treeview"
        self.tree = ttk.Treeview(
            self,
            columns=col_ids,
            show="headings",
            selectmode="browse",
            height=height,
            style=self._style_name,
        )

        for col_id, heading, width, anchor in self._columns:
            self.tree.heading(col_id, text=heading, anchor=anchor)
            self.tree.column(col_id, width=width, minwidth=max(60, width // 2), anchor=anchor, stretch=True)

        self._y_scroll = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        self._x_scroll = ctk.CTkScrollbar(self, orientation="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=self._y_scroll.set, xscrollcommand=self._x_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        self._y_scroll.grid(row=0, column=1, sticky="ns", padx=(2, 6), pady=(8, 0))
        self._x_scroll.grid(row=1, column=0, sticky="ew", padx=(8, 0), pady=(2, 6))

        self._empty_label = ctk.CTkLabel(
            self,
            text=self._empty_message,
            font=font(13),
            text_color=COLORS["text_muted"],
            fg_color=COLORS["surface"],
        )

        self.tree.bind("<<TreeviewSelect>>", self._handle_select)
        self.tree.bind("<Double-1>", self._handle_double_click)

        self.apply_theme()

    def apply_theme(self) -> None:
        """Synchronize ttk.Treeview colors with CustomTkinter's active Light/Dark mode."""
        is_dark = ctk.get_appearance_mode().lower() == "dark"
        bg = "#151F32" if is_dark else "#FFFFFF"
        fg = "#F1F5F9" if is_dark else "#0F172A"
        heading_bg = "#1B2840" if is_dark else "#F8FAFC"
        heading_fg = "#CBD5E1" if is_dark else "#334155"
        selected_bg = "#2563EB"
        odd_bg = "#182338" if is_dark else "#F8FAFC"

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(
            self._style_name,
            background=bg,
            fieldbackground=bg,
            foreground=fg,
            rowheight=32,
            borderwidth=0,
            relief="flat",
            font=(FONT_FAMILY, 10),
        )
        style.configure(
            f"{self._style_name}.Heading",
            background=heading_bg,
            foreground=heading_fg,
            borderwidth=0,
            relief="flat",
            padding=(8, 6),
            font=(FONT_FAMILY, 10, "bold"),
        )
        style.map(
            self._style_name,
            background=[("selected", selected_bg)],
            foreground=[("selected", "#FFFFFF")],
        )
        style.map(
            f"{self._style_name}.Heading",
            background=[("active", heading_bg)],
        )

        self.tree.tag_configure("odd", background=odd_bg)
        self.tree.tag_configure("even", background=bg)
        for status_name, (l_bg, l_fg, d_bg, d_fg) in ROW_STATUS_COLORS.items():
            self.tree.tag_configure(
                status_name,
                background=d_bg if is_dark else l_bg,
                foreground=d_fg if is_dark else l_fg,
            )

    def set_rows(
        self,
        rows: Sequence[tuple[Sequence[Any], Any, str | None]],
        empty_message: str | None = None,
    ) -> None:
        """Replace table contents.

        Each item in `rows` is a tuple: (display_values, payload_object, optional_status_tag).
        """
        for item_id in self.tree.get_children():
            self.tree.delete(item_id)
        self._row_payloads.clear()

        if empty_message is not None:
            self._empty_message = empty_message

        if not rows:
            self._empty_label.configure(text=self._empty_message)
            self._empty_label.place(relx=0.5, rely=0.52, anchor="center")
            return

        self._empty_label.place_forget()
        for idx, (values, payload, status_tag) in enumerate(rows):
            tag = status_tag if status_tag in ROW_STATUS_COLORS else ("odd" if idx % 2 else "even")
            iid = self.tree.insert("", "end", values=tuple(values), tags=(tag,))
            self._row_payloads[iid] = payload

    def get_selected_payload(self) -> Any | None:
        """Return the payload object bound to the currently selected row, or None."""
        selection = self.tree.selection()
        if not selection:
            return None
        return self._row_payloads.get(selection[0])

    def _handle_select(self, _event: Any) -> None:
        if self._on_select is not None:
            self._on_select(self.get_selected_payload())

    def _handle_double_click(self, _event: Any) -> None:
        payload = self.get_selected_payload()
        if payload is not None and self._on_double_click is not None:
            self._on_double_click(payload)
