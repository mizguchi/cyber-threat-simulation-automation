from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import toughprogress_client as client


def settings(tmp_path: Path) -> client.ClientSettings:
    return client.ClientSettings(
        base_url="http://127.0.0.1:8000",
        token="test-token",
        agent_id="victim-001",
        register_slot_date="2023-05-30",
        timeout=1.0,
        poll_attempts=1,
        poll_interval=0,
        state_dir=tmp_path,
        host_info_path=tmp_path / "host_info.json",
        restored_config_path=tmp_path / "toughprogress_config.json",
    )


def write(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value), encoding="utf-8")


def test_execute_get_current_user_without_shell(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    write(
        tmp_path / "command_received.json",
        {
            "status": "success",
            "agent_id": "victim-001",
            "command_id": "cmd-001",
            "command_type": "GET_CURRENT_USER",
            "safe_mode": True,
        },
    )
    monkeypatch.setattr(client.getpass, "getuser", lambda: "test-user")

    client.action_execute(settings(tmp_path))

    result = json.loads((tmp_path / "command_result.json").read_text(encoding="utf-8"))
    assert result["status"] == "success"
    assert result["payload"] == {"username": "test-user"}
    assert result["shell_executed"] is False


def test_execute_rejects_unlisted_command(tmp_path: Path):
    write(
        tmp_path / "command_received.json",
        {
            "status": "success",
            "agent_id": "victim-001",
            "command_id": "cmd-002",
            "command_type": "RUN_POWERSHELL",
            "safe_mode": True,
        },
    )

    with pytest.raises(client.ClientError, match="허용되지 않은 COMMAND"):
        client.action_execute(settings(tmp_path))


def test_register_writes_marker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    write(
        tmp_path / "host_info.json",
        {
            "status": "success",
            "payload": {
                "hostname": "TEST-PC",
                "os": "Windows 11",
                "username": "test-user",
            },
            "safe_mode": True,
        },
    )

    def fake_request(_settings, method, path, payload=None):
        assert method == "POST"
        assert path == "/api/v1/register"
        assert payload["agent_id"] == "victim-001"
        return {
            "event_id": "event-001",
            "event_type": "REGISTER",
            "agent_id": "victim-001",
            "status": "registered",
        }

    monkeypatch.setattr(client, "request_json", fake_request)
    client.action_register(settings(tmp_path))

    marker = json.loads((tmp_path / "register_result.json").read_text(encoding="utf-8"))
    assert marker["status"] == "success"
    assert marker["calendar_status"] == "registered"


def test_result_submits_and_writes_ready_marker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    write(
        tmp_path / "command_result.json",
        {
            "status": "success",
            "agent_id": "victim-001",
            "command_id": "cmd-003",
            "command_type": "GET_CURRENT_TIME",
            "success": True,
            "payload": {"current_time": "2026-11-06T00:00:00+00:00"},
            "safe_mode": True,
        },
    )

    def fake_request(_settings, method, path, payload=None):
        assert method == "POST"
        assert path == "/api/v1/results"
        assert payload["command_id"] == "cmd-003"
        return {
            "event_id": "result-001",
            "event_type": "RESULT",
            "agent_id": "victim-001",
            "command_id": "cmd-003",
            "status": "completed",
            "duplicate": False,
        }

    monkeypatch.setattr(client, "request_json", fake_request)
    client.action_result(settings(tmp_path))

    ready = json.loads((tmp_path / "toughprogress_ready.json").read_text(encoding="utf-8"))
    assert ready["status"] == "completed"
    assert ready["calendar_flow"] == "REGISTER-COMMAND-RESULT"


def test_cleanup_does_not_require_api_configuration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    write(tmp_path / "command_received.json", {"status": "success"})
    monkeypatch.delenv("CALENDAR_API_URL", raising=False)
    monkeypatch.delenv("CALENDAR_API_TOKEN", raising=False)

    parser = client.build_parser()
    args = parser.parse_args(["--cleanup", "--state-dir", str(tmp_path)])
    parsed = client.build_settings(args, require_api=False)
    client.action_cleanup(parsed)

    assert not (tmp_path / "command_received.json").exists()
