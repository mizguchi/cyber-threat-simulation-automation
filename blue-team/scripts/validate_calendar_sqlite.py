import argparse
import json
import sqlite3
from datetime import datetime, timezone, timedelta
from importlib.metadata import version
from pathlib import Path

from sigma.collection import SigmaCollection
from sigma.backends.sqlite import sqliteBackend

parser = argparse.ArgumentParser()
parser.add_argument("--input", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()

rules_root = Path(__file__).resolve().parents[1] / "rules"
args.output.mkdir(parents=True, exist_ok=True)

records = [
    json.loads(line)
    for line in args.input.read_text(encoding="utf-8-sig").splitlines()
    if line.strip()
]
if not records:
    raise ValueError("Input contains no events")

required = {"timestamp", "Computer", "agent_id", "event_type", "status"}
kst = timezone(timedelta(hours=9))

for index, record in enumerate(records, start=1):
    missing = required - record.keys()
    if missing:
        raise ValueError(f"Event {index}: missing fields {sorted(missing)}")

    # This input is from the confirmed Korean-local-time lab server.
    original = record["timestamp"]
    parsed = datetime.strptime(original, "%Y-%m-%d %H:%M:%S,%f")
    record["OriginalTimestamp"] = original
    record["timestamp"] = parsed.replace(tzinfo=kst).isoformat(
        timespec="milliseconds"
    )

    # Preserve A03's string comparison rather than silently converting booleans.
    if "duplicate" in record and not isinstance(record["duplicate"], str):
        raise ValueError(f"Event {index}: duplicate must be a string")

columns = sorted(
    set().union(*(record.keys() for record in records))
    | {"command_id", "duplicate"}
)

def quote_identifier(value):
    return '"' + value.replace('"', '""') + '"'

connection = sqlite3.connect(":memory:")
connection.row_factory = sqlite3.Row
connection.execute(
    "CREATE TABLE logs ("
    + ", ".join(f"{quote_identifier(c)} TEXT" for c in columns)
    + ")"
)

insert = (
    "INSERT INTO logs ("
    + ", ".join(quote_identifier(c) for c in columns)
    + ") VALUES ("
    + ", ".join("?" for _ in columns)
    + ")"
)
connection.executemany(
    insert,
    [[record.get(column) for column in columns] for record in records],
)

invalid_times = connection.execute(
    "SELECT COUNT(*) FROM logs WHERE julianday(timestamp) IS NULL"
).fetchone()[0]
if invalid_times:
    raise ValueError(f"SQLite cannot parse {invalid_times} timestamps")

def load_rules(paths):
    text = "\n---\n".join(
        path.read_text(encoding="utf-8-sig") for path in paths
    )
    return SigmaCollection.from_yaml(text)

summary = {
    "input_events": len(records),
    "timestamp_assumption": "Original server timestamps are Asia/Seoul",
    "versions": {
        "sqlite": sqlite3.sqlite_version,
        "pysigma": version("pysigma"),
        "backend": version("pysigma-backend-sqlite"),
    },
    "results": {},
}

def execute_queries(label, queries):
    counts = []
    for index, query in enumerate(queries, start=1):
        prefix = args.output / f"{label}-{index}"
        prefix.with_suffix(".sql").write_text(query, encoding="utf-8")
        matches = [dict(row) for row in connection.execute(query)]
        prefix.with_suffix(".json").write_text(
            json.dumps(matches, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        counts.append(len(matches))
    summary["results"][label] = counts
    print(f"{label}: {counts}")

for label in ("A01", "A02", "A03"):
    path = rules_root / "calendar" / f"{label}.yml"
    queries = sqliteBackend().convert(load_rules([path]))
    execute_queries(label, queries)

correlation_paths = [
    rules_root / "calendar" / "A02.yml",
    rules_root / "calendar" / "A03.yml",
    rules_root / "correlation" / "C01.yml",
]
queries = sqliteBackend().convert(load_rules(correlation_paths))
execute_queries("C01", queries)

(args.output / "summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
connection.close()
print("Completed. Review generated SQL and result JSON files.")