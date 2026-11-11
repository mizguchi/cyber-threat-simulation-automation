import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

parser = argparse.ArgumentParser(
    description="Normalize Calendar API events without modifying the source."
)
parser.add_argument("--input", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
parser.add_argument("--server", required=True,
                    help="Confirmed source API server, not the analysis computer")
args = parser.parse_args()

if args.input.resolve() == args.output.resolve():
    raise ValueError("Input and output must be different files")
if not args.server.strip():
    raise ValueError("Source server is required")

raw = args.input.read_bytes()
source_hash = hashlib.sha256(raw).hexdigest()
events = []

for number, line in enumerate(raw.decode("utf-8-sig").splitlines(), start=1):
    if not line.strip():
        continue

    match = re.match(
        r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}).*?\bevent_type=",
        line,
    )
    if not match:
        raise ValueError(f"Unrecognized event at line {number}")

    timestamp = match.group(1)
    datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S,%f")

    fields = dict(re.findall(r"(\w+)=([^\s]+)", line))
    required = {"event_type", "agent_id", "status"}
    if not required.issubset(fields):
        raise ValueError(f"Missing required fields at line {number}")

    if fields["event_type"] in ("COMMAND", "RESULT"):
        if not fields.get("command_id"):
            raise ValueError(f"Missing command_id at line {number}")

    record = dict(fields)
    record.update({
        "timestamp": timestamp,
        "Computer": args.server.strip(),
        "ComputerSource": "explicit_verified_source_server",
        "SourceFile": str(args.input.resolve()),
        "SourceSHA256": source_hash,
        "SourceLine": number,
    })
    events.append(record)

if not events:
    raise ValueError("No events found")

args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(
    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in events),
    encoding="utf-8",
)
print(f"Saved events: {len(events)}")
print(f"Source SHA256: {source_hash}")
print(f"Output: {args.output}")