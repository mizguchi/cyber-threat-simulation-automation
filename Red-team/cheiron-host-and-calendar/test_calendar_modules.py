from __future__ import annotations

import json
import sys
from pathlib import Path

import calendar_command_seed
import host_information_discovery


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def test_host_information_discovery(tmp_path, monkeypatch):
    write_json(
        tmp_path / "process_hollowing_completed.json",
        {
            "status": "completed",
            "module": "PLUSINJECT_SIMULATION",
            "safe_mode": True,
            "injection_performed": False,
        },
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["host_information_discovery.py", "--state-dir", str(tmp_path), "--agent-id", "victim-001"],
    )
    assert host_information_discovery.main() == 0
    result = json.loads((tmp_path / "host_info.json").read_text(encoding="utf-8"))
    assert result["status"] == "success"
    assert result["safe_mode"] is True
    assert result["agent_id"] == "victim-001"
    assert set(result["payload"]) == {"hostname", "os", "username"}


def test_calendar_command_seed(tmp_path, monkeypatch):
    write_json(
        tmp_path / "register_result.json",
        {"status": "success", "safe_mode": True, "agent_id": "victim-001"},
    )

    observed = {}

    def fake_post(url, token, payload, timeout):
        observed.update(url=url, token=token, payload=payload, timeout=timeout)
        return {
            "command_id": "command-001",
            "agent_id": "victim-001",
            "command_type": "GET_HOST_INFO",
            "status": "pending",
        }

    monkeypatch.setattr(calendar_command_seed, "post_json", fake_post)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "calendar_command_seed.py",
            "--state-dir",
            str(tmp_path),
            "--base-url",
            "http://127.0.0.1:8000",
            "--token",
            "test-token",
            "--agent-id",
            "victim-001",
            "--command",
            "GET_HOST_INFO",
        ],
    )
    assert calendar_command_seed.main() == 0
    result = json.loads((tmp_path / "command_seed_result.json").read_text(encoding="utf-8"))
    assert result["status"] == "success"
    assert result["command_id"] == "command-001"
    assert observed["payload"]["command_type"] == "GET_HOST_INFO"
    assert "token" not in result


def test_calendar_command_seed_rejects_unlisted_command(tmp_path, monkeypatch):
    write_json(
        tmp_path / "register_result.json",
        {"status": "success", "safe_mode": True, "agent_id": "victim-001"},
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "calendar_command_seed.py",
            "--state-dir",
            str(tmp_path),
            "--base-url",
            "http://127.0.0.1:8000",
            "--token",
            "test-token",
            "--command",
            "cmd.exe /c whoami",
        ],
    )
    assert calendar_command_seed.main() == 1
    result = json.loads((tmp_path / "command_seed_result.json").read_text(encoding="utf-8"))
    assert result["status"] == "failed"
    assert "허용되지 않은 COMMAND" in result["error"]
