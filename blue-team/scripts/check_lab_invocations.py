"""Offline regression cases for the L rules. Requires PyYAML.

Validates mapped process-creation fields against this rule set's selector
conditions. This is a rule-condition check, not an EVTX or Chainsaw replay.
Exits with status 1 when any case differs from its expected result.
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
    field, _, operator = key.partition("|")
    value = event.get(field)
    if not isinstance(value, str):
        return False
    alternatives = values if isinstance(values, list) else [values]
    if operator == "":
        # Sigma's plain field match: whole value, case-insensitive.
        return any(value.casefold() == item.casefold() for item in alternatives)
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


def boundary_cases(script, action):
    # Quoting, backslash and "--" boundaries. Expected values were compared with
    # Windows CPython 3.12 argv and the client's argparse option scan.
    python = r"C:\Python\python.exe"
    arg = " " + action if action else ""
    commands = [
        ("attached X value", f"-uXutf8 {script}{arg}", True),
        ("attached W value", f"-uWignore {script}{arg}", True),
        ("separate W value", f"-uW ignore {script}{arg}", True),
        ("W filter value", f"-W error::DeprecationWarning {script}{arg}", True),
        ("X key=value", f"-X frozen_modules=off {script}{arg}", True),
        ("repeated short flags", f"-E -s -B -OO {script}{arg}", True),
        ("hash-based pycs value", f"--check-hash-based-pycs never {script}{arg}", True),
        ("interactive after script", f"-i {script}{arg}", True),
        ("relative directory", f"lab/{script}{arg}", True),
        ("quoted directory with space", f'"BAS lab/{script}"{arg}', True),
        ("dash-leading path after interpreter --", f"-- -scratch/{script}{arg}", True),
        ("escaped quote before direct script", rf'-uX "sample=foo\" with spaces" {script}{arg}', True),
        ("mixed quoting in interpreter value", rf'-uXsample="foo bar" {script}{arg}', True),
        ("attached module mode", f"-um./{script}{arg}", False),
        ("attached code mode", f"-uc./{script}{arg}", False),
        ("module mode after flags", f"-um compileall {script}{arg}", False),
        ("runpy module", f"-m runpy {script}{arg}", False),
        ("code mode payload", f'-c "import runpy" {script}{arg}', False),
        ("escaped quote inside interpreter value", rf'-uX "sample=foo\" {script} hidden" ', False),
        ("name inside X value", f'-X "a={script}" copy_file.py{arg}', False),
        ("pyw suffix", f"{script}w{arg}", False),
        ("versioned basename", f"{script[:-3]}_v2.py{arg}", False),
    ]
    examples = [(name, python, f"python {args}", expected) for name, args, expected in commands]
    examples += [
        ("tab separator", python, f"python\t{script}{arg}", True),
        # The CRT reads an empty argv[0], so "python" becomes the script.
        ("leading space", python, f" python {script}{arg}", False),
    ]
    if action:
        commands = [
            ("action after -- is data", f"{script} -- {action}", False),
            ('action after quoted "--" is data', f'{script} "--" {action}', False),
            ("-- inside a value", f'{script} --agent-id "inside -- here" {action}', True),
            ("odd backslash keeps quote literal", rf'{script} --check --agent-id "sample\" {action} value"', False),
            ("even backslashes close value", rf'{script} --agent-id "sample\\" {action}', True),
            ("adjacent quotes inside value", rf'{script} --check --agent-id "sample"" {action} value"', False),
            ("quote opened inside value", f'{script} --check --agent-id=sample" {action} value"', False),
            ("empty value before action", f'{script} --agent-id "" {action}', True),
            ("trailing -- after action", f"{script} {action} --", True),
            ("-- and data after action", f"{script} {action} -- extra", True),
            ('quoted "--" after action', f'{script} {action} "--"', True),
            ("action after option value", f"{script} --timeout 5 {action}", True),
            ("action before other options", f"{script} {action} --timeout 5", True),
            ("action after interpreter options", f"-uX utf8 {script} {action}", True),
            ("quoted script and action", f'"{script}" "{action}"', True),
            ("action as attached value", f"{script} --check --agent-id={action}", False),
            ("action with attached value", f"{script} {action}=1", False),
            ("upper-case action", f"{script} {action.upper()}", False),
            ("action before script", f"{action} {script}", False),
        ]
        examples += [(name, python, f"python {args}", expected) for name, args, expected in commands]
    return examples


def selection_matches(selection, event):
    return all(field_matches(key, value, event) for key, value in selection.items())


def condition_matches(detection, event):
    """Evaluate 'a and not b' terms; a term may be a parenthesised 'x or y' group."""
    result = True
    for term in detection["condition"].split(" and "):
        negate = term.startswith("not ")
        names = term.removeprefix("not ").strip("()").split(" or ")
        value = any(selection_matches(detection[name], event) for name in names)
        result = result and (value != negate)
    return result


def condition_names(condition):
    terms = condition.split(" and ")
    return [name for term in terms for name in term.removeprefix("not ").strip("()").split(" or ")]


def main():
    passed = total = 0
    for number, stem in enumerate(SCRIPTS, start=1):
        code = f"L{number:02}"
        rule = yaml.safe_load((RULES / f"{code}.yml").read_text(encoding="utf-8-sig"))
        assert rule["logsource"] == {"category": "process_creation", "product": "windows"}
        detection = rule["detection"]
        names = condition_names(detection["condition"])
        if len(set(names)) != len(names) or set(names) != set(detection) - {"condition"}:
            raise ValueError(f"{code}: review fixture for changed condition")
        for case, image, command, expected in (
            cases(stem + ".py", ACTIONS.get(number))
            + boundary_cases(stem + ".py", ACTIONS.get(number))
        ):
            event = {"Image": image, "CommandLine": command}
            actual = condition_matches(detection, event)
            total += 1
            passed += actual == expected
            if actual != expected:
                print(f"{code} {case}: expected {expected}, got {actual}")
    print(f"L rules (synthetic process-creation fields): {passed}/{total}")
    return int(passed != total)


if __name__ == "__main__":
    raise SystemExit(main())
