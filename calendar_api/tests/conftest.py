from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from config import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        host="127.0.0.1",
        port=8000,
        api_token="test-token",
        db_path=tmp_path / "test-calendar.db",
        register_slot_date="2023-05-30",
        command_slot_dates=("2023-07-30", "2023-07-31"),
        allowed_commands=("GET_HOST_INFO", "GET_CURRENT_USER", "GET_CURRENT_TIME"),
    )


@pytest.fixture
def client(settings: Settings):
    application = create_app(settings)
    with TestClient(application) as test_client:
        yield test_client


@pytest.fixture
def auth_headers() -> dict[str, str]:
    return {"Authorization": "Bearer test-token"}


@pytest.fixture
def register_payload() -> dict[str, object]:
    return {
        "agent_id": "victim-001",
        "slot_date": "2023-05-30",
        "payload": {"hostname": "TEST-PC", "os": "Windows 11", "username": "test-user"},
        "encoding": "plain-json",
    }
