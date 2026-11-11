import json
import re
import sqlite3
from pathlib import Path

from sigma.collection import SigmaCollection
from sigma.backends.sqlite import sqliteBackend

rules_root = Path(__file__).resolve().parents[1] / "rules" / "behavior"
output = Path(r"C:\Tools\BAS-Logs\behavior-variant-check")
output.mkdir(parents=True, exist_ok=True)

python = r"C:\Python312\python.exe"
temp = r"C:\Users\LAB\AppData\Local\Temp"
win_temp = r"C:\Windows\Temp"

cases = [
    ("H01", "Renamed partial file",
     {"Image": python, "TargetFilename": temp + r"\other_name.part"}, 1),
    ("H01", "Windows Temp and pythonw",
     {"Image": r"D:\Python\pythonw.exe",
      "TargetFilename": win_temp + r"\new_folder\random.part"}, 1),
    ("H01", "Outside monitored temporary paths",
     {"Image": python, "TargetFilename": r"D:\Downloads\random.part"}, 0),
    ("H01", "Different extension",
     {"Image": python, "TargetFilename": temp + r"\random.zip"}, 0),

    ("H02", "Renamed executable",
     {"ParentImage": python, "Image": temp + r"\renamed_runner.exe"}, 1),
    ("H02", "Windows Temp executable",
     {"ParentImage": python, "Image": win_temp + r"\sub\worker.exe"}, 1),
    ("H02", "Outside monitored temporary paths",
     {"ParentImage": python, "Image": r"D:\Tools\worker.exe"}, 0),
    ("H02", "Different parent",
     {"ParentImage": r"C:\Windows\explorer.exe",
      "Image": temp + r"\worker.exe"}, 0),

    ("H03", "Renamed executable and DLL",
     {"Image": temp + r"\worker.exe",
      "ImageLoaded": temp + r"\renamed_library.dll"}, 1),
    ("H03", "Windows Temp executable and DLL",
     {"Image": win_temp + r"\worker.exe",
      "ImageLoaded": win_temp + r"\sub\library.dll"}, 1),
    ("H03", "DLL outside monitored temporary paths",
     {"Image": temp + r"\worker.exe",
      "ImageLoaded": r"D:\Libraries\library.dll"}, 0),
    ("H03", "Different module extension",
     {"Image": temp + r"\worker.exe",
      "ImageLoaded": temp + r"\library.exe"}, 0),

    ("H04", "System32 Notepad",
     {"ParentImage": python,
      "Image": r"C:\Windows\System32\notepad.exe"}, 1),
    ("H04", "Different WindowsApps package version",
     {"ParentImage": python,
      "Image": r"C:\Program Files\WindowsApps\Microsoft.WindowsNotepad_99.0.0.0_x64__8wekyb3d8bbwe\Notepad\Notepad.exe"}, 1),
    ("H04", "Renamed target is outside rule scope",
     {"ParentImage": python,
      "Image": r"C:\Windows\System32\editor.exe"}, 0),
    ("H04", "PowerShell parent",
     {"ParentImage": r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
      "Image": r"C:\Windows\System32\notepad.exe"}, 0),
]

columns = ["Image", "ParentImage", "TargetFilename", "ImageLoaded"]
queries = {}

for label in ("H01", "H02", "H03", "H04"):
    source = (rules_root / f"{label}.yml").read_text(encoding="utf-8-sig")
    converted = sqliteBackend().convert(SigmaCollection.from_yaml(source))
    if len(converted) != 1:
        raise ValueError(f"{label}: expected one SQL query")
    queries[label] = converted[0]
    (output / f"{label}.sql").write_text(converted[0], encoding="utf-8")

checks = []
for rule, name, event, expected in cases:
    with sqlite3.connect(":memory:") as connection:
        connection.create_function(
            "regexp", 2,
            lambda pattern, value: (
                int(re.search(pattern, str(value)) is not None)
                if value is not None else 0
            )
        )
        connection.execute(
            "CREATE TABLE logs ("
            + ", ".join(f'"{c}" TEXT' for c in columns) + ")"
        )
        connection.execute(
            "INSERT INTO logs VALUES (?, ?, ?, ?)",
            [event.get(c) for c in columns],
        )
        actual = len(connection.execute(queries[rule]).fetchall())

    passed = actual == expected
    checks.append({
        "rule": rule, "case": name, "synthetic": True,
        "event": event, "expected": expected,
        "actual": actual, "pass": passed,
    })
    print(f"{rule} | {name}: expected={expected}, actual={actual}, PASS={passed}")

(output / "results.json").write_text(
    json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(f"Passed: {sum(c['pass'] for c in checks)}/{len(checks)}")
raise SystemExit(0 if all(c["pass"] for c in checks) else 1)