"""Shared message dialogs and modal helper utilities."""

from tkinter import messagebox
import customtkinter as ctk

from gui.theme import COLORS, font


def show_success(message: str, title: str = "Success", parent: ctk.CTkBaseClass | None = None) -> None:
    """Display a clear confirmation dialog after a successful action."""
    messagebox.showinfo(title, message, parent=parent)


def show_error(message: str, title: str = "Error", parent: ctk.CTkBaseClass | None = None) -> None:
    """Display a clear, user-friendly error dialog."""
    messagebox.showerror(title, message, parent=parent)


def show_warning(message: str, title: str = "Warning", parent: ctk.CTkBaseClass | None = None) -> None:
    """Display a warning dialog."""
    messagebox.showwarning(title, message, parent=parent)


def ask_confirm(message: str, title: str = "Confirm Action", parent: ctk.CTkBaseClass | None = None) -> bool:
    """Ask the user to confirm a destructive or significant action."""
    return bool(messagebox.askyesno(title, message, parent=parent))


class BaseModalDialog(ctk.CTkToplevel):
    """Centered modal dialog window with consistent styling and Escape-to-close."""

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        title: str,
        width: int = 560,
        height: int = 600,
    ) -> None:
        super().__init__(parent)
        self.title(title)
        self.configure(fg_color=COLORS["bg"])
        self.resizable(True, True)
        self.minsize(min(width, 420), min(height, 420))

        self.transient(parent.winfo_toplevel())
        self.grab_set()
        self.bind("<Escape>", lambda _event: self.destroy())

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkLabel(
            self,
            text=title,
            font=font(18, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        header.grid(row=0, column=0, sticky="ew", padx=22, pady=(18, 8))

        self.body = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.body.grid(row=1, column=0, sticky="nsew", padx=20, pady=4)
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_columnconfigure(1, weight=1)

        self.footer = ctk.CTkFrame(self, fg_color="transparent")
        self.footer.grid(row=2, column=0, sticky="ew", padx=20, pady=(10, 18))

        self._center_on_parent(parent, width, height)

    def _center_on_parent(self, parent: ctk.CTkBaseClass, width: int, height: int) -> None:
        self.update_idletasks()
        top = parent.winfo_toplevel()
        px = top.winfo_rootx()
        py = top.winfo_rooty()
        pw = top.winfo_width()
        ph = top.winfo_height()
        x = max(20, px + (pw - width) // 2)
        y = max(20, py + (ph - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def add_field_label(self, row: int, column: int, text: str, columnspan: int = 1) -> None:
        """Place a clean form field label inside the modal body."""
        label = ctk.CTkLabel(
            self.body,
            text=text,
            font=font(12, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        label.grid(
            row=row,
            column=column,
            columnspan=columnspan,
            sticky="w",
            padx=14,
            pady=(10, 2),
        )
