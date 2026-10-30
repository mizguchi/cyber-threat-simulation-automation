from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from database import transaction


class ServiceError(Exception):
    status_code = 400


class NotFoundError(ServiceError):
    status_code = 404


class ConflictError(ServiceError):
    status_code = 409


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _serialize(payload: dict[str, Any] | str) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def _deserialize(payload: str) -> dict[str, Any] | str:
    try:
        return json.loads(payload)
    except json.JSONDecodeError:
        return payload


def _event_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "event_id": row["event_id"],
        "event_type": row["event_type"],
        "agent_id": row["agent_id"],
        "command_id": row["command_id"],
        "slot_date": row["slot_date"],
        "command_type": row["command_type"],
        "payload": _deserialize(row["payload"]),
        "encoding": row["encoding"],
        "status": row["status"],
        "success": None if row["success"] is None else bool(row["success"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def register_agent(db_path: Path, *, agent_id: str, slot_date: str, payload: dict[str, Any], encoding: str) -> dict[str, Any]:
    now = utc_now()
    event_id = str(uuid.uuid4())
    with transaction(db_path) as connection:
        connection.execute(
            """
            INSERT INTO agents (agent_id, hostname, os_name, username, last_registered_at, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(agent_id) DO UPDATE SET
                hostname = excluded.hostname,
                os_name = excluded.os_name,
                username = excluded.username,
                last_registered_at = excluded.last_registered_at,
                updated_at = excluded.updated_at
            """,
            (
                agent_id,
                str(payload.get("hostname", "")),
                str(payload.get("os", "")),
                str(payload.get("username", "")),
                now,
                now,
                now,
            ),
        )
        connection.execute(
            """
            INSERT INTO events (
                event_id, event_type, agent_id, command_id, slot_date, command_type,
                payload, encoding, status, success, created_at, updated_at
            ) VALUES (?, 'REGISTER', ?, NULL, ?, NULL, ?, ?, 'registered', NULL, ?, ?)
            """,
            (event_id, agent_id, slot_date, _serialize(payload), encoding, now, now),
        )
    return {"event_id": event_id, "event_type": "REGISTER", "agent_id": agent_id, "status": "registered"}


def create_command(
    db_path: Path,
    *,
    agent_id: str,
    slot_date: str,
    command_type: str,
    payload: dict[str, Any] | str,
    encoding: str,
    allowed_commands: tuple[str, ...],
) -> dict[str, Any]:
    if command_type not in allowed_commands:
        raise ServiceError(f"허용되지 않은 COMMAND입니다: {command_type}")
    now = utc_now()
    event_id = str(uuid.uuid4())
    command_id = str(uuid.uuid4())
    with transaction(db_path) as connection:
        if connection.execute("SELECT 1 FROM agents WHERE agent_id = ?", (agent_id,)).fetchone() is None:
            raise NotFoundError(f"등록되지 않은 agent_id입니다: {agent_id}")
        connection.execute(
            """
            INSERT INTO events (
                event_id, event_type, agent_id, command_id, slot_date, command_type,
                payload, encoding, status, success, created_at, updated_at
            ) VALUES (?, 'COMMAND', ?, ?, ?, ?, ?, ?, 'pending', NULL, ?, ?)
            """,
            (event_id, agent_id, command_id, slot_date, command_type, _serialize(payload), encoding, now, now),
        )
    return {"command_id": command_id, "agent_id": agent_id, "command_type": command_type, "status": "pending"}


def get_next_command(db_path: Path, agent_id: str) -> dict[str, Any] | None:
    with transaction(db_path, immediate=True) as connection:
        if connection.execute("SELECT 1 FROM agents WHERE agent_id = ?", (agent_id,)).fetchone() is None:
            raise NotFoundError(f"등록되지 않은 agent_id입니다: {agent_id}")
        row = connection.execute(
            """
            SELECT * FROM events
            WHERE agent_id = ? AND event_type = 'COMMAND' AND status = 'pending'
            ORDER BY created_at ASC, event_id ASC LIMIT 1
            """,
            (agent_id,),
        ).fetchone()
        if row is None:
            return None
        now = utc_now()
        connection.execute("UPDATE events SET status = 'delivered', updated_at = ? WHERE event_id = ?", (now, row["event_id"]))
        result = _event_dict(row)
        result["status"] = "delivered"
        result["updated_at"] = now
        return result


def create_result(
    db_path: Path,
    *,
    agent_id: str,
    command_id: str,
    success: bool,
    payload: dict[str, Any] | str,
    encoding: str,
) -> dict[str, Any]:
    with transaction(db_path, immediate=True) as connection:
        existing = connection.execute(
            "SELECT * FROM events WHERE command_id = ? AND event_type = 'RESULT'", (command_id,)
        ).fetchone()
        if existing is not None:
            if existing["agent_id"] != agent_id:
                raise ConflictError("command_id와 agent_id가 일치하지 않습니다.")
            result = _event_dict(existing)
            result["duplicate"] = True
            return result

        command = connection.execute(
            "SELECT * FROM events WHERE command_id = ? AND event_type = 'COMMAND'", (command_id,)
        ).fetchone()
        if command is None:
            raise NotFoundError(f"존재하지 않는 command_id입니다: {command_id}")
        if command["agent_id"] != agent_id:
            raise ConflictError("command_id와 agent_id가 일치하지 않습니다.")
        if command["status"] != "delivered":
            raise ConflictError("전달된 COMMAND에만 RESULT를 등록할 수 있습니다.")

        now = utc_now()
        event_id = str(uuid.uuid4())
        result_status = "completed" if success else "failed"
        connection.execute(
            """
            INSERT INTO events (
                event_id, event_type, agent_id, command_id, slot_date, command_type,
                payload, encoding, status, success, created_at, updated_at
            ) VALUES (?, 'RESULT', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                agent_id,
                command_id,
                command["slot_date"],
                command["command_type"],
                _serialize(payload),
                encoding,
                result_status,
                1 if success else 0,
                now,
                now,
            ),
        )
        connection.execute(
            "UPDATE events SET status = ?, updated_at = ? WHERE event_id = ?",
            (result_status, now, command["event_id"]),
        )
    return {
        "event_id": event_id,
        "event_type": "RESULT",
        "agent_id": agent_id,
        "command_id": command_id,
        "status": result_status,
        "duplicate": False,
    }


def list_agents(db_path: Path) -> list[dict[str, Any]]:
    with transaction(db_path) as connection:
        rows = connection.execute("SELECT * FROM agents ORDER BY last_registered_at DESC, agent_id ASC").fetchall()
    return [dict(row) for row in rows]


def list_events(db_path: Path, agent_id: str | None = None) -> list[dict[str, Any]]:
    with transaction(db_path) as connection:
        if agent_id is None:
            rows = connection.execute("SELECT * FROM events ORDER BY created_at DESC, event_id DESC").fetchall()
        else:
            if connection.execute("SELECT 1 FROM agents WHERE agent_id = ?", (agent_id,)).fetchone() is None:
                raise NotFoundError(f"등록되지 않은 agent_id입니다: {agent_id}")
            rows = connection.execute(
                "SELECT * FROM events WHERE agent_id = ? ORDER BY created_at ASC, event_id ASC", (agent_id,)
            ).fetchall()
    return [_event_dict(row) for row in rows]


def list_results(db_path: Path, agent_id: str) -> list[dict[str, Any]]:
    return [event for event in list_events(db_path, agent_id) if event["event_type"] == "RESULT"]
