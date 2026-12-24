"""Filesystem path helpers for assets and persistent user save data."""

from pathlib import Path

from platformdirs import user_data_dir

from activate_agility.core.config import APP_NAME

SAVE_FILENAME = "gamestatus.json"


def get_assets_dir() -> Path:
    """Return the path to the repository-level ``assets`` directory."""
    # src/activate_agility/core/paths.py -> repo root is 3 parents up
    assets_dir = Path(__file__).resolve().parents[3] / "assets"
    if not assets_dir.is_dir():
        msg = f"Assets directory not found at {assets_dir}"
        raise FileNotFoundError(msg)
    return assets_dir


def get_save_path() -> Path:
    """Return the OS-appropriate user save file path for game status."""
    return Path(user_data_dir(APP_NAME)) / SAVE_FILENAME
