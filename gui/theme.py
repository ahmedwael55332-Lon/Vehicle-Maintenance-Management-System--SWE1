"""Centralized colors, typography, and spacing constants for the CustomTkinter UI."""

# Surface and layout colors: (light_mode, dark_mode)
# Neutral desktop palette with one disciplined steel-blue accent.
COLORS = {
    "bg": ("#F3F4F6", "#16181D"),
    "surface": ("#FFFFFF", "#1E2128"),
    "surface_alt": ("#F7F8FA", "#242832"),
    "border": ("#D8DCE2", "#313641"),
    "sidebar": ("#1F242D", "#121419"),
    "sidebar_hover": ("#2B313C", "#1F232C"),
    "sidebar_active": ("#333B48", "#2B313C"),
    "sidebar_text": ("#C7CDD6", "#C7CDD6"),
    "sidebar_muted": ("#818996", "#78808C"),
    "text": ("#1F2328", "#E6EAF0"),
    "text_muted": ("#5F6773", "#959EAA"),
    "primary": "#2B5B84",
    "primary_hover": "#214869",
    "secondary": ("#E9ECEF", "#2A2F3A"),
    "secondary_hover": ("#DCE0E5", "#353B48"),
    "secondary_text": ("#1F2328", "#E6EAF0"),
    "danger": "#B42318",
    "danger_hover": "#912018",
    "success": "#246B45",
    "success_hover": "#1B5235",
    "warning": "#9A6700",
    "warning_hover": "#7D5400",
    "info": "#2B5B84",
}

# Restrained semantic tag colors for ttk.Treeview rows: (light_bg, light_fg, dark_bg, dark_fg)
ROW_STATUS_COLORS = {
    "Overdue": ("#FDF2F2", "#8A1C1C", "#351E21", "#F2A2A2"),
    "Due Soon": ("#FCF7EB", "#7A5200", "#332A19", "#E9C77B"),
    "Up to Date": ("#F2F8F5", "#1F5739", "#1B2E24", "#92CEAD"),
    "Completed": ("#F2F5F9", "#284B6E", "#1E2833", "#9CC0E3"),
    "Cancelled": ("#F4F5F7", "#656D78", "#252932", "#8E96A3"),
    "Inactive": ("#FCF7EB", "#7A5200", "#332A19", "#E9C77B"),
    "Sold": ("#F4F5F7", "#656D78", "#252932", "#8E96A3"),
}

# Native Windows typography
FONT_FAMILY = "Segoe UI"
MONO_FONT = "Consolas"


def font(size: int = 12, weight: str = "normal", mono: bool = False) -> tuple[str, int, str]:
    """Return a consistent CTkFont tuple."""
    family = MONO_FONT if mono else FONT_FAMILY
    return (family, size, weight)


# Crisp desktop spacing tokens
PAD_PAGE = 20
PAD_CARD = 14
CORNER_RADIUS = 6
BTN_RADIUS = 5
INPUT_HEIGHT = 32
