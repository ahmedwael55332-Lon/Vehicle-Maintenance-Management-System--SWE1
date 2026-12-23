"""Lightweight diagnostic logging setup writing technical details to data/app.log."""

import logging
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_LOG_PATH = BASE_DIR / "data" / "app.log"


def get_logger(name: str = "vehicle_maintenance", log_path: Path | None = None) -> logging.Logger:
    """Return a configured logger that writes structured entries to a local log file."""
    target_path = Path(log_path) if log_path is not None else DEFAULT_LOG_PATH
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    file_handler = logging.FileHandler(target_path, encoding="utf-8")
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.propagate = False

    return logger
