from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS agents (
    agent_id TEXT PRIMARY KEY,
    hostname TEXT,
    os_name TEXT,
    username TEXT,
    last_registered_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL CHECK (event_type IN ('REGISTER', 'COMMAND', 'RESULT')),
    agent_id TEXT NOT NULL,
    command_id TEXT,
    slot_date TEXT NOT NULL,
    command_type TEXT,
    payload TEXT NOT NULL,
    encoding TEXT NOT NULL,
    status TEXT NOT NULL,
    success INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (agent_id) REFERENCES agents(agent_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_events_agent_created ON events(agent_id, created_at);
CREATE INDEX IF NOT EXISTS idx_events_pending_commands ON events(agent_id, event_type, status, created_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_command_event ON events(command_id) WHERE event_type = 'COMMAND';
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_result_per_command ON events(command_id) WHERE event_type = 'RESULT';
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path: Path) -> None:
    with connect(db_path) as connection:
        connection.executescript(SCHEMA)


def check_db(db_path: Path) -> bool:
    try:
        with connect(db_path) as connection:
            return connection.execute("SELECT 1").fetchone()[0] == 1
    except sqlite3.Error:
        return False


@contextmanager
def transaction(db_path: Path, *, immediate: bool = False) -> Iterator[sqlite3.Connection]:
    connection = connect(db_path)
    try:
        if immediate:
            connection.execute("BEGIN IMMEDIATE")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
