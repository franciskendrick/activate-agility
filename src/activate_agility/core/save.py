"""Persistent game status (high score and user options)."""

import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class OptionsData:
    """User-configurable game options persisted across sessions."""

    fullscreen: bool = True
    music: bool = True
    sound: bool = True
    window_size: tuple[int, int] | None = None

    def as_dict(self) -> dict[str, bool]:
        """Return a shallow mapping of boolean toggle option names to their values."""
        return {
            "fullscreen": self.fullscreen,
            "music": self.music,
            "sound": self.sound,
        }


@dataclass
class GameStatus:
    """Persisted save data stored outside the repository."""

    highscore: int = 0
    options_data: OptionsData = field(default_factory=OptionsData)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-compatible dictionary."""
        data = asdict(self)
        win_size = self.options_data.window_size
        data["options_data"]["window_size"] = list(win_size) if win_size is not None else None
        return data


def _coerce_bool(value: Any, default: bool) -> bool:
    return value if isinstance(value, bool) else default


def _coerce_window_size(value: Any) -> tuple[int, int] | None:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    width, height = value
    if isinstance(width, bool) or isinstance(height, bool):
        return None
    if not isinstance(width, int) or not isinstance(height, int):
        return None
    if width <= 0 or height <= 0:
        return None
    return (width, height)


def load_game_status(path: Path) -> GameStatus:
    """Load game status from ``path``, returning defaults on missing or invalid JSON."""
    if not path.is_file():
        return GameStatus()

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return GameStatus()

    if not isinstance(raw, dict):
        return GameStatus()

    raw_score = raw.get("highscore", 0)
    is_valid_score = isinstance(raw_score, int) and not isinstance(raw_score, bool)
    highscore = max(0, raw_score) if is_valid_score else 0

    raw_options = raw.get("options_data", {})
    if not isinstance(raw_options, dict):
        raw_options = {}

    options = OptionsData(
        fullscreen=_coerce_bool(raw_options.get("fullscreen"), True),
        music=_coerce_bool(raw_options.get("music"), True),
        sound=_coerce_bool(raw_options.get("sound"), True),
        window_size=_coerce_window_size(raw_options.get("window_size")),
    )
    return GameStatus(highscore=highscore, options_data=options)


def save_game_status(status: GameStatus, path: Path) -> None:
    """Atomically write ``status`` as formatted JSON to ``path``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(status.to_dict(), indent=4) + "\n"

    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            tmp_file.write(payload)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
