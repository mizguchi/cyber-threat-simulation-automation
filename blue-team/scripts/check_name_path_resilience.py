"""Synthetic name/path resilience checks for the L, LA and H rules. Requires PyYAML.

Builds Sysmon-like events (ID 1, 7, 11) for each lab module under renamed and
moved scripts, interpreters and state directories, plus benign look-alikes.
Expected values follow the behaviour: a case "should detect" only when the lab
module actually ran. File and image-load events outside the lab Sysmon include
filter (AppData\\Local\\Temp, Windows\\Temp) are dropped before evaluation.

Mismatches must be listed in KNOWN_LIMITS with a reason; an unlisted mismatch,
or a listed limit that no longer occurs, exits with status 1. Does not execute
red-team programs.

Usage: python check_name_path_resilience.py [--rules DIR] [--events-json FILE]
"""
import argparse
import json
import re
from pathlib import Path

import yaml

from check_lab_invocations import ACTIONS, SCRIPTS, field_matches

TEMP = r"C:\Users\LAB\AppData\Local\Temp"
STATE = TEMP + r"\toughprogress_bas"
OTHER = r"D:\Other Lab"
PYTHON = r"C:\Python312\python.exe"
RENAMED_PY = OTHER + r"\rt\svc.exe"
CATEGORY = {"process_creation": 1, "file_event": 11, "image_load": 7}
RUNNER_SHA256 = "SHA256=EB07BA0F1B61A2D9038FDB2E341ADD0D84B50DBEBE407F38B9ED10F294C38EC2"

# Constant marker names from the module sources (not derived from __file__).
MARKERS = {
    1: ["infrastructure_check.json"], 2: ["phishing_page_display.json"],
    3: [r"download\zip_download_k3j9x.part", "zip_download_result.json"],
    4: [r"extracted\stage2\toughprogress_config.json", r"extracted\stage2\plusinject_sim.json"],
    5: ["tmpq1w2e3r4.tmp"], 6: ["tmpa1s2d3f4.tmp"], 7: ["tmpz1x2c3v4.tmp"],
    8: ["host_info.json.tmp"], 9: ["register_result.json.tmp"], 10: ["command_seed_result.json.tmp"],
    11: ["calendar_operator_display.json.tmp"], 12: ["command_received.json.tmp"],
    13: ["command_result.json.tmp"], 14: ["result_submitted.json.tmp", "toughprogress_ready.json.tmp"],
    15: ["scenario_result.json.tmp"], 16: ["cleanup_result.json.tmp"],
}
# Rules that identify each module: L and LA by number, plus related H rules.
GROUPS = {n: {f"L{n:02}", f"LA{n:02}"} for n in range(1, 17)}
GROUPS[3] |= {"H01"}
GROUPS[5] |= {"H02", "H03"}
GROUPS[7] |= {"H04"}

# (module, case) -> reason. Behaviour-based expectation is not met by the rules.
KNOWN_LIMITS = {}
for n in range(1, 17):
    KNOWN_LIMITS[(n, "same name, unrelated contents")] = "L rules match the script basename only"
    KNOWN_LIMITS[(n, "renamed, script and state outside Temp")] = (
        "markers outside Temp are not collected by the lab Sysmon filter")
    KNOWN_LIMITS[(n, "renamed interpreter and renamed script")] = (
        "file events carry no OriginalFileName; LA rules need a python.exe/pythonw.exe writer")
for n in (6,):
    for case in ("renamed script", "renamed, moved script", "renamed, script and state outside Temp",
                 "renamed interpreter and renamed script"):
        KNOWN_LIMITS[(n, case)] = "module writes only random tempfile names and starts no child"
for n in (5, 7):
    # Child-process events (runner, Notepad) are collected outside Temp; they still need a python.exe parent.
    KNOWN_LIMITS.pop((n, "renamed, script and state outside Temp"))
    KNOWN_LIMITS[(n, "renamed interpreter and renamed script")] = (
        "child-process rules need a python.exe/pythonw.exe ParentImage; file events have no OriginalFileName")
BENIGN_LIMITS = {
    "other program writes host_info.json.tmp": "LA08 matches the marker name; writer content is not visible",
    "Python writes a .part file in Temp": "H01 matches any Python .part file in Temp",
    "Python starts another executable in Temp": "H02 matches any Python child executable in Temp",
    "Python opens system Notepad": "H04 cannot tell UI automation from the lab simulation",
}


def proc(image, cmd, parent=PYTHON, ofn="python.exe", **extra):
    return {"EventID": 1, "Image": image, "CommandLine": cmd, "ParentImage": parent,
            "OriginalFileName": ofn, **extra}


def module_events(n, script, interpreter=PYTHON, state=STATE):
    action = f" {ACTIONS[n]}" if n in ACTIONS else ""
    events = [proc(interpreter, f'python "{script}"{action}', parent=r"C:\Windows\py.exe")]
    events += [{"EventID": 11, "Image": interpreter, "TargetFilename": f"{state}\\{m}"} for m in MARKERS[n]]
    if n == 5:
        runner_dir = str(Path(script).parent).replace("/", "\\")
        runner = runner_dir + r"\TestDllRunner.exe"
        events.append(proc(runner, runner, parent=interpreter, ofn="TestDllRunner.exe", Hashes=RUNNER_SHA256))
        events.append({"EventID": 7, "Image": runner, "ImageLoaded": runner_dir + r"\test.dll"})
    if n == 7:
        events.append(proc(r"C:\Windows\System32\notepad.exe", r'"C:\Windows\System32\notepad.exe"',
                           parent=interpreter, ofn="NOTEPAD.EXE"))
    return events


def collected(event):
    path = event.get("TargetFilename") or event.get("ImageLoaded")
    if event["EventID"] in (7, 11):
        return any(p.casefold() in path.casefold() for p in (r"\AppData\Local\Temp" + "\\", r"\Windows\Temp" + "\\"))
    return True


def module_cases():
    for n, stem in enumerate(SCRIPTS, 1):
        name = stem + ".py"
        yield n, "original name and path", module_events(n, f"{STATE}\\{name}"), True
        yield n, "renamed script", module_events(n, f"{STATE}\\renamed.py"), True
        yield n, "moved script", module_events(n, f"{OTHER}\\{name}"), True
        yield n, "renamed, moved script", module_events(n, f"{OTHER}\\renamed.py"), True
        yield n, "renamed, script and state outside Temp", module_events(n, f"{OTHER}\\renamed.py", state=OTHER + r"\state"), True
        yield n, "renamed interpreter", module_events(n, f"{OTHER}\\{name}", interpreter=RENAMED_PY), True
        yield n, "renamed interpreter and renamed script", module_events(n, f"{OTHER}\\renamed.py", interpreter=RENAMED_PY), True
        # Same basename, but the module behaviour (markers, children) is absent.
        yield n, "same name, unrelated contents", [proc(PYTHON, f'python "{OTHER}\\{name}"' + (f" {ACTIONS[n]}" if n in ACTIONS else ""))], False
        yield n, "benign script, same option", [proc(PYTHON, f'python "{OTHER}\\maintenance.py"' + (f" {ACTIONS[n]}" if n in ACTIONS else ""))], False


def benign_cases():
    py = lambda path: {"EventID": 11, "Image": PYTHON, "TargetFilename": path}
    yield "Python atomic write settings.json.tmp", [py(TEMP + r"\app\settings.json.tmp")], set()
    yield "Python writes a prefixed marker-like name", [py(TEMP + r"\app\my_host_info.json.tmp"), py(TEMP + r"\app\old_register_result.json.tmp")], set()
    yield "Python writes final JSON without .tmp", [py(TEMP + r"\app\host_info.json"), py(TEMP + r"\app\command_result.json")], set()
    yield "other program writes host_info.json.tmp", [py(TEMP + r"\inventory\host_info.json.tmp")], set()
    yield "Python writes a .part file in Temp", [py(TEMP + r"\pip\pkg-1.0.whl.part")], set()
    yield "Python writes stage2-like JSON elsewhere", [py(TEMP + r"\build\config\toughprogress_config.json")], set()
    yield "Python starts renamed where.exe outside Temp", [proc(OTHER + r"\bin\tool.exe", "tool.exe python", ofn="where.exe")], set()
    yield "Python starts another executable in Temp", [proc(TEMP + r"\setup\installer.exe", "installer.exe", ofn="installer.exe")], set()
    yield "Python opens system Notepad", [proc(r"C:\Program Files\WindowsApps\Microsoft.WindowsNotepad_11.2609.11.0_x64__8wekyb3d8bbwe\Notepad\Notepad.exe",
                                              r"C:\Windows\System32\notepad.exe", ofn="-")], set()
    yield "Explorer starts renamed system Notepad", [proc(OTHER + r"\bin\editor.exe", "editor.exe", parent=r"C:\Windows\explorer.exe", ofn="NOTEPAD.EXE")], set()
    yield "non-Python process writes register_result.json.tmp", [{"EventID": 11, "Image": r"C:\Tools\sync.exe", "TargetFilename": STATE + r"\register_result.json.tmp"}], set()


# --- Sigma subset evaluator: and/or/not with parentheses over named selections.
def tokenize(text):
    return re.findall(r"\(|\)|[A-Za-z_][A-Za-z0-9_]*", text)


def evaluate(tokens, selections, event):
    pos = 0

    def expr():
        nonlocal pos
        value = term()
        while pos < len(tokens) and tokens[pos] == "or":
            pos += 1
            value = term() or value
        return value

    def term():
        nonlocal pos
        value = factor()
        while pos < len(tokens) and tokens[pos] == "and":
            pos += 1
            value = factor() and value
        return value

    def factor():
        nonlocal pos
        token = tokens[pos]; pos += 1
        if token == "not":
            return not factor()
        if token == "(":
            value = expr(); pos += 1
            return value
        return all(field_matches(k, v, event) for k, v in selections[token].items())

    return expr()


def load_rules(root):
    rules = {}
    for path in sorted(Path(root).rglob("*.yml")):
        rule = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
        category = rule.get("logsource", {}).get("category")
        if category in CATEGORY and path.stem[0] in "LH":
            detection = dict(rule["detection"])
            rules[path.stem] = (CATEGORY[category], tokenize(detection.pop("condition")), detection)
    return rules


def fired(rules, events):
    hits = set()
    for event in filter(collected, events):
        for code, (eid, tokens, selections) in rules.items():
            if event["EventID"] == eid and evaluate(tokens, selections, event):
                hits.add(code)
    return hits


def legacy_scope(rules):
    """Previous 128 L-rule scope checks, kept as reproductions of the existing limits."""
    total = 0
    for n, stem in enumerate(SCRIPTS, 1):
        action = " " + ACTIONS.get(n, "")
        for label, script, expected in [
            ("original", stem + ".py", True), ("rename", "renamed.py", False),
            ("other user", "C:\\Users\\Other\\" + stem + ".py", True),
            ("drive and spaces", "D:\\Other Lab\\" + stem + ".py", True),
            ("relative", ".\\other\\" + stem + ".py", True),
            ("rename and move", "D:\\Other Lab\\renamed.py", False),
            ("same name unrelated contents", stem + ".py", True),
            ("benign same option", "maintenance.py", False),
        ]:
            event = {"EventID": 1, "Image": PYTHON, "CommandLine": f'python "{script}"{action}'}
            actual = f"L{n:02}" in fired(rules, [event])
            total += 1
            if actual != expected:
                raise AssertionError((n, label, expected, actual))
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rules", default=Path(__file__).resolve().parents[1] / "rules")
    parser.add_argument("--events-json", help="write the collected events as Sysmon-shaped JSON for Chainsaw")
    parser.add_argument("--allow-mismatch", action="store_true", help="report only (for comparing older rule sets)")
    args = parser.parse_args()
    rules = load_rules(args.rules)
    print(f"Existing L-rule scope reproductions: {legacy_scope(rules)}/128")

    rows, unexpected, export = [], [], []
    for n, case, events, should in module_cases():
        hits = fired(rules, events) & GROUPS[n]
        rows.append(("module", n, case, should, bool(hits), sorted(hits), KNOWN_LIMITS.get((n, case))))
        export.append((f"M{n:02} {case}", events))
    for case, events, _ in benign_cases():
        hits = fired(rules, events)
        rows.append(("benign", 0, case, False, bool(hits), sorted(hits), BENIGN_LIMITS.get(case)))
        export.append((f"B {case}", events))

    counts = {"pass": 0, "known limit": 0}
    for kind, n, case, should, actual, hits, limit in rows:
        if actual == should and limit is None:
            counts["pass"] += 1
        elif actual != should and limit is not None:
            counts["known limit"] += 1
        else:
            unexpected.append((kind, n, case, should, actual, hits, limit))
    module_rows = [r for r in rows if r[0] == "module"]
    print(f"Module scenarios: {len(module_rows)}, detected {sum(r[4] for r in module_rows if r[3])}/"
          f"{sum(r[3] for r in module_rows)} behaviour runs, "
          f"{sum(r[4] for r in module_rows if not r[3])} hits on look-alike invocations")
    benign_rows = [r for r in rows if r[0] == "benign"]
    print(f"Benign scenarios: {len(benign_rows)}, with hits {sum(r[4] for r in benign_rows)}")
    print(f"Result: {counts['pass']} as expected, {counts['known limit']} listed limits, {len(unexpected)} unexpected")
    for row in unexpected:
        print("UNEXPECTED", row)
    for kind, n, case, should, actual, hits, limit in rows:
        if limit and actual != should:
            print(f"  limit {kind} {n:02} {case}: expected {should}, got {actual} {hits} - {limit}")

    if args.events_json:
        out, record = [], 0
        for label, events in export:
            for event in filter(collected, events):
                record += 1
                data = {k: v for k, v in event.items() if k != "EventID"}
                out.append({"Event": {"System": {"EventRecordID": record, "EventID": event["EventID"],
                            "Provider": "Microsoft-Windows-Sysmon", "TimeCreated": "2026-12-02T00:00:00Z"},
                            "EventData": data}, "case": label})
        Path(args.events_json).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return 0 if args.allow_mismatch or not unexpected else 1


if __name__ == "__main__":
    raise SystemExit(main())
