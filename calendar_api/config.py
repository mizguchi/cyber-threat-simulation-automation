from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from models import ALLOWED_COMMANDS

BASE_DIR = Path(__file__).resolve().parent


def _load_env_file(path: Path) -> None:
    """Load a small KEY=VALUE .env file without an extra dependency."""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    api_token: str
    db_path: Path
    register_slot_date: str
    command_slot_dates: tuple[str, ...]
    allowed_commands: tuple[str, ...]

    @classmethod
    def from_env(cls) -> "Settings":
        _load_env_file(BASE_DIR / ".env")
        command_dates = tuple(
            value.strip()
            for value in os.getenv("COMMAND_SLOT_DATES", "2023-07-30,2023-07-31").split(",")
            if value.strip()
        )
        db_value = os.getenv("CALENDAR_DB_PATH", str(BASE_DIR / "calendar.db"))
        return cls(
            host=os.getenv("CALENDAR_API_HOST", "127.0.0.1"),
            port=int(os.getenv("CALENDAR_API_PORT", "8000")),
            api_token=os.getenv("CALENDAR_API_TOKEN", "change-me-local-only"),
            db_path=Path(db_value).expanduser().resolve(),
            register_slot_date=os.getenv("REGISTER_SLOT_DATE", "2023-05-30"),
            command_slot_dates=command_dates,
            allowed_commands=ALLOWED_COMMANDS,
        )

