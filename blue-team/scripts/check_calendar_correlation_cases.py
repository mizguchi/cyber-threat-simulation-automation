import copy
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

folder = Path(r"C:\Tools\BAS-Logs")
records = [
    json.loads(line)
    for line in (folder / "calendar-run1-normalized.jsonl")
    .read_text(encoding="utf-8-sig").splitlines()
    if line.strip()
]
query = (folder / "calendar-sqlite-run1" / "C01-1.sql").read_text(
    encoding="utf-8"
)

delivery = next(
    r for r in records
    if r["event_type"] == "COMMAND" and r["status"] == "delivered"
)
result = next(
    r for r in records
    if r["event_type"] == "RESULT"
    and r["status"] == "completed"
    and r.get("duplicate") == "False"
    and all(r.get(k) == delivery.get(k)
            for k in ("Computer", "agent_id", "command_id"))
)

fmt = "%Y-%m-%d %H:%M:%S,%f"
sent = datetime.strptime(delivery["timestamp"], fmt)

cases = [
    ("Original pair", None, None, 1),
    ("Different server", "Computer", delivery["Computer"] + "-OTHER", 0),
    ("Different command", "command_id", delivery["command_id"] + "-OTHER", 0),
    ("Different agent", "agent_id", delivery["agent_id"] + "-OTHER", 0),
    ("Result before command", "timestamp",
     (sent - timedelta(seconds=1)).strftime(fmt), 0),
    ("Over five minutes", "timestamp",
     (sent + timedelta(seconds=301)).strftime(fmt), 0),
    ("Duplicate result", "duplicate", "True", 0),
    ("Exactly five minutes", "timestamp",
     (sent + timedelta(seconds=300)).strftime(fmt), 1),
]

columns = [
    "timestamp", "Computer", "agent_id",
    "command_id", "event_type", "status", "duplicate"
]
checks = []

for name, field, value, expected in cases:
    candidate = copy.deepcopy(result)
    if field:
        candidate[field] = value

    with sqlite3.connect(":memory:") as connection:
        connection.execute(
            "CREATE TABLE logs ("
            + ", ".join(f'"{c}" TEXT' for c in columns) + ")"
        )
        for event in (delivery, candidate):
            row = dict(event)
            # Same timestamp mapping as the main validation script.
            row["timestamp"] = datetime.strptime(
                row["timestamp"], fmt
            ).isoformat(timespec="milliseconds") + "+09:00"
            connection.execute(
                "INSERT INTO logs VALUES (?, ?, ?, ?, ?, ?, ?)",
                [row.get(c) for c in columns],
            )
        actual = len(connection.execute(query).fetchall())

    passed = actual == expected
    checks.append({
        "case": name, "expected": expected,
        "actual": actual, "pass": passed
    })
    print(f"{name}: expected={expected}, actual={actual}, PASS={passed}")

output = folder / "calendar-sqlite-run1" / "correlation-cases.json"
output.write_text(json.dumps(checks, indent=2), encoding="utf-8")
print(f"Passed: {sum(c['pass'] for c in checks)}/{len(checks)}")
raise SystemExit(0 if all(c["pass"] for c in checks) else 1)