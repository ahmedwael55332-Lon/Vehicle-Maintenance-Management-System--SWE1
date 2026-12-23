"""Business logic for loading, validating, and saving application preferences."""

from pathlib import Path
from typing import Any

from utils.exceptions import ValidationError
from utils.file_manager import (
    ACTIVE_SETTINGS_PATH,
    DEFAULT_SETTINGS_TEMPLATE,
    load_json_file,
    load_settings,
    save_json_file,
)
from utils.validators import validate_choice, validate_non_negative_int, validate_required_text

ALLOWED_DISTANCE_UNITS: tuple[str, ...] = ("km", "mi")
ALLOWED_APPEARANCE_MODES: tuple[str, ...] = ("System", "Light", "Dark")
ALLOWED_COLOR_THEMES: tuple[str, ...] = ("blue", "dark-blue", "green")


class SettingsService:
    """Manages runtime user preferences stored in data/settings.json."""

    def __init__(
        self,
        settings_path: Path | None = None,
        defaults_path: Path | None = None,
    ) -> None:
        self.settings_path = Path(settings_path) if settings_path is not None else ACTIVE_SETTINGS_PATH
        self.defaults_path = Path(defaults_path) if defaults_path is not None else DEFAULT_SETTINGS_TEMPLATE
        loaded = load_settings(self.settings_path, self.defaults_path)
        try:
            self._current: dict[str, Any] = self._validate_settings(loaded)
        except ValidationError:
            # Recover safely if settings.json was manually edited with invalid values.
            defaults = load_json_file(self.defaults_path)
            self._current = self._validate_settings(defaults)
            save_json_file(self.settings_path, self._current)

    def get_all(self) -> dict[str, Any]:
        """Return a shallow copy of active settings."""
        return dict(self._current)

    def get(self, key: str, default: Any = None) -> Any:
        """Read a single preference value."""
        return self._current.get(key, default)

    def _validate_settings(self, merged: dict[str, Any]) -> dict[str, Any]:
        currency = validate_required_text(merged.get("currency_symbol"), "Currency symbol", 5)
        distance_unit = validate_choice(
            merged.get("distance_unit"), ALLOWED_DISTANCE_UNITS, "Distance unit"
        )
        appearance = validate_choice(
            merged.get("appearance_mode"), ALLOWED_APPEARANCE_MODES, "Appearance mode"
        )
        color_theme = validate_choice(
            merged.get("color_theme"), ALLOWED_COLOR_THEMES, "Color theme"
        )

        due_soon_days = validate_non_negative_int(merged.get("due_soon_days"), "Due-soon days")
        due_soon_km = validate_non_negative_int(merged.get("due_soon_km"), "Due-soon distance")
        if due_soon_days == 0 or due_soon_km == 0:
            raise ValidationError("Alert thresholds (days and distance) must be greater than zero.")

        sample_seeded = bool(merged.get("sample_data_seeded", False))

        return {
            **merged,
            "currency_symbol": currency,
            "distance_unit": distance_unit,
            "due_soon_days": due_soon_days,
            "due_soon_km": due_soon_km,
            "appearance_mode": appearance,
            "color_theme": color_theme,
            "sample_data_seeded": sample_seeded,
        }

    def update(self, updates: dict[str, Any]) -> dict[str, Any]:
        """Validate updated preferences, persist them to JSON, and refresh memory."""
        merged = {**self._current, **updates}
        validated = self._validate_settings(merged)
        save_json_file(self.settings_path, validated)
        self._current = validated
        return self.get_all()
