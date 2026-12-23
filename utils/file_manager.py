"""File reading and writing helpers for JSON settings and CSV/TXT report exports."""

import csv
import json
from pathlib import Path
from typing import Any, Sequence

from utils.exceptions import FileOperationError

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SETTINGS_TEMPLATE = BASE_DIR / "resources" / "default_settings.json"
ACTIVE_SETTINGS_PATH = BASE_DIR / "data" / "settings.json"


def load_json_file(file_path: Path) -> dict[str, Any]:
    """Read and return a JSON object from disk."""
    try:
        with Path(file_path).open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise FileOperationError(f"Could not read JSON file '{file_path}': {exc}") from exc

    if not isinstance(data, dict):
        raise FileOperationError(f"Expected a JSON object in '{file_path}'.")
    return data


def save_json_file(file_path: Path, data: dict[str, Any]) -> None:
    """Write a dictionary to disk as formatted JSON."""
    target = Path(file_path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
    except OSError as exc:
        raise FileOperationError(f"Could not write JSON file '{target}': {exc}") from exc


def load_settings(
    settings_path: Path | None = None,
    defaults_path: Path | None = None,
) -> dict[str, Any]:
    """Load active settings, falling back to default_settings.json when missing or invalid."""
    active_file = Path(settings_path) if settings_path is not None else ACTIVE_SETTINGS_PATH
    template_file = Path(defaults_path) if defaults_path is not None else DEFAULT_SETTINGS_TEMPLATE

    defaults = load_json_file(template_file)

    if not active_file.exists():
        save_json_file(active_file, defaults)
        return defaults

    try:
        saved = load_json_file(active_file)
    except FileOperationError:
        save_json_file(active_file, defaults)
        return defaults

    # Merge missing keys from defaults while preserving user preferences.
    merged = {**defaults, **saved}
    if merged != saved:
        save_json_file(active_file, merged)
    return merged


def resolve_non_conflicting_path(file_path: Path | str) -> Path:
    """Return a unique file path by appending _1, _2, ... when a file already exists."""
    candidate = Path(file_path)
    if not candidate.exists():
        return candidate

    counter = 1
    stem = candidate.stem
    suffix = candidate.suffix
    parent = candidate.parent
    while candidate.exists():
        candidate = parent / f"{stem}_{counter}{suffix}"
        counter += 1
    return candidate


def export_rows_to_csv(
    file_path: Path | str,
    headers: Sequence[str],
    rows: Sequence[Sequence[Any]],
    overwrite: bool = True,
) -> Path:
    """Write tabular report data to a UTF-8 CSV file and return the saved path."""
    target = Path(file_path) if overwrite else resolve_non_conflicting_path(file_path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            for row in rows:
                writer.writerow(row)
        return target
    except OSError as exc:
        raise FileOperationError(f"Could not export CSV report to '{target}': {exc}") from exc


def export_text_report(
    file_path: Path | str,
    content: str,
    overwrite: bool = True,
) -> Path:
    """Write a formatted text report to disk and return the saved path."""
    target = Path(file_path) if overwrite else resolve_non_conflicting_path(file_path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as file:
            file.write(content)
        return target
    except OSError as exc:
        raise FileOperationError(f"Could not export text report to '{target}': {exc}") from exc


def read_text_file(file_path: Path | str) -> str:
    """Read and return the contents of a UTF-8 text file safely."""
    target = Path(file_path)
    try:
        with target.open("r", encoding="utf-8") as file:
            return file.read()
    except OSError as exc:
        raise FileOperationError(f"Could not read file '{target}': {exc}") from exc
