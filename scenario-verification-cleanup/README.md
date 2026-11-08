# Scenario Verification & Cleanup

CHEIRON BAS safe-mode simulation: Procedure 14 (Scenario Verification) and Procedure 15 (Scenario Cleanup).

## Contents

- `scenario_verification.py`: Validates prior 13 procedure result markers, timestamps, safe-mode flags, agent/command consistency, and mock Calendar API REGISTER ??COMMAND ??RESULT flow.
- `scenario_cleanup.py`: Cleans temporary simulation artifacts within the designated test directory; supports `--dry-run` to preview targets without deleting them.
- `examples/scenario_result.json`: Result from integration verification.
- `examples/cleanup_result.json`: Result from cleanup dry-run.

## Run

Python 3.12 and prerequisite simulation result files are required. The Calendar API must be running and configured for the verification step.

```powershell
$env:CALENDAR_API_URL = 'http://127.0.0.1:8000'
$env:TOUGHPROGRESS_AGENT_ID = 'victim-001'
# Supply CALENDAR_API_TOKEN securely through your local test environment.
py -3.12 .\scenario_verification.py
py -3.12 .\scenario_cleanup.py --dry-run
```

The scripts use `%TEMP%\toughprogress_bas` as their default workspace; place the scripts there when following the CHEIRON Procedure commands.

## Integration test (2026-11-08)

- Verification: `success`, 13 procedures verified, Calendar flow `completed`, 39 events, no errors.
- Cleanup: `success` in `--dry-run` mode, 0 files/directories deleted, no errors.
- Actual destructive cleanup has **not** been validated by this test.

## Security notes

Do not commit API tokens, credentials, local private data, or operational secrets. Inspect JSON examples and Python sources before publishing. The ATT&CK technique assignment in CHEIRON was a mandatory UI placeholder and does not represent the verification or cleanup behavior.

## Integration note

The scenario start marker must be written before Procedure 1, and `zip_validate_extract.py` must not overwrite it during Procedure 4. Coordinate the updated version of that file with its owner.