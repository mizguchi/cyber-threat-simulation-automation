"""Offline regression cases for the L rules. Requires PyYAML.

Validates mapped process-creation fields against this rule set's selector
conditions. This is a rule-condition check, not an EVTX or Chainsaw replay.
"""
import re
from pathlib import Path

import yaml


RULES = Path(__file__).resolve().parents[1] / "rules" / "lab"
# The fixture describes the intended invocation independently from the YAML.
SCRIPTS = [
    "infrastructure_check", "phishing_page_display", "zip_download",
    "zip_validate_extract", "stage2_safe_simulation", "restore_marker_check",
    "plusinject_sim", "host_information_discovery", "toughprogress_client",
    "calendar_command_seed", "calendar_operator_display", "toughprogress_client",
    "toughprogress_client", "toughprogress_client", "scenario_verification",
    "scenario_cleanup",
]
ACTIONS = {9: "--register", 12: "--poll", 13: "--execute", 14: "--result"}


def field_matches(key, values, event):
    field, operator = key.split("|")
    value = event.get(field)
    if not isinstance(value, str):
        return False
    alternatives = values if isinstance(values, list) else [values]
    if operator == "endswith":
        return any(value.casefold().endswith(item.casefold()) for item in alternatives)
    if operator == "contains":
        return any(item.casefold() in value.casefold() for item in alternatives)
    if operator == "re":
        return any(re.search(pattern, value) is not None for pattern in alternatives)
    raise ValueError(f"Unsupported modifier for this fixture: {operator}")


def cases(script, action):
    # Windows Sysmon Event 1 fields, constructed without executing any commands.
    python = r"C:\Python\python.exe"
    py = r"C:\Windows\py.exe"
    arg = " " + action if action else ""
    examples = [
        ("direct", python, f"python {script}{arg}", True),
        ("launcher 3.12", py, f"py -3.12 {script}{arg}", True),
        ("launcher 3.14", py, f"py -3.14 {script}{arg}", True),
        ("pythonw", r"C:\Python\pythonw.exe", f'pythonw "{script}"{arg}', True),
        ("quoted paths", python, f'"C:\\Program Files\\Python\\python.exe" "D:\\BAS lab\\{script}"{arg}', True),
        ("upper case", python, f"python {script.upper()}{arg}", True),
        ("interpreter settings", python, f"python -I -X utf8 -- ./{script}{arg}", True),
        ("copied as data", python, f"python copy_file.py {script}{arg}", False),
        ("module argument", python, f"python -m compileall {script}{arg}", False),
        ("code argument", python, f'python -c "print(1)" {script}{arg}', False),
        ("similar basename", python, f"python backup_{script}{arg}", False),
        ("similar suffix", python, f"python {script}.bak{arg}", False),
        ("not Python", r"C:\Windows\System32\cmd.exe", f"cmd /c echo {script}{arg}", False),
        ("missing image", None, f"python {script}{arg}", False),
        ("missing command line", python, None, False),
        ("combined interpreter flags", python, f"python -uX utf8 {script}{arg}", True),
    ]
    if action:
        examples.extend([
            ("no action", py, f"py -3.12 {script}", False),
            ("longer option", py, f"py -3.12 {script} {action}-preview", False),
            ("option after another argument", py, f"py -3.12 {script} --quiet {action}", True),
            ("quoted action", python, f'python {script} "{action}"', True),
            ("action inside another value", python,
             f'python {script} --check --agent-id "sample {action} value"', False),
        ])
    return examples


def main():
    passed = total = 0
    for number, stem in enumerate(SCRIPTS, start=1):
        code = f"L{number:02}"
        rule = yaml.safe_load((RULES / f"{code}.yml").read_text(encoding="utf-8-sig"))
        assert rule["logsource"] == {"category": "process_creation", "product": "windows"}
        detection = rule["detection"]
        terms = detection["condition"].split(" and ")
        selectors = {term.removeprefix("not "): not term.startswith("not ") for term in terms}
        if len(selectors) != len(terms) or set(selectors) != set(detection) - {"condition"}:
            raise ValueError(f"{code}: review fixture for changed condition")
        for case, image, command, expected in cases(stem + ".py", ACTIONS.get(number)):
            event = {"Image": image, "CommandLine": command}
            actual = all(
                all(field_matches(key, value, event) for key, value in detection[name].items())
                == required
                for name, required in selectors.items()
            )
            total += 1
            passed += actual == expected
            if actual != expected:
                print(f"{code} {case}: expected {expected}, got {actual}")
    print(f"L rules (synthetic process-creation fields): {passed}/{total}")
    return int(passed != total)


if __name__ == "__main__":
    raise SystemExit(main())
