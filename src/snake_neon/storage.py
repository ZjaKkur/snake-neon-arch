"""XDG-compliant persistent settings and high-score storage."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path


@dataclass
class UserState:
    best_score: int = 0
    wrap_walls: bool = False
    sound_enabled: bool = True
    theme: str = "neon"  # "neon" | "classic"


def get_data_dir() -> Path:
    xdg_data = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg_data) if xdg_data else Path.home() / ".local" / "share"
    return base / "snake-neon"


def get_state_path() -> Path:
    return get_data_dir() / "state.json"


def load_state(path: Path | None = None) -> UserState:
    state_path = path or get_state_path()
    try:
        raw = json.loads(state_path.read_text(encoding="utf-8"))
        theme = raw.get("theme", "neon")
        if theme not in ("neon", "classic"):
            theme = "neon"
        return UserState(
            best_score=max(0, int(raw.get("best_score", 0))),
            wrap_walls=bool(raw.get("wrap_walls", False)),
            sound_enabled=bool(raw.get("sound_enabled", True)),
            theme=theme,
        )
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        return UserState()


def save_state(state: UserState, path: Path | None = None) -> None:
    state_path = path or get_state_path()
    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = state_path.with_suffix(".json.tmp")
        tmp_path.write_text(
            json.dumps(asdict(state), indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp_path, state_path)
    except OSError:
        # Never crash the game if filesystem is read-only
        pass
