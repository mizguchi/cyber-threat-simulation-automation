"""Windows BAS: create a fixed test process suspended, resume, and clean up. No injection."""

import argparse
import json
import os
from pathlib import Path
import ctypes
from ctypes import wintypes as W
import sys
import tempfile
from datetime import datetime, timezone


def read_object(path):
    if path.stat().st_size > 1024 * 1024:
        raise ValueError(f"JSON exceeds 1 MiB: {path.name}")
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON must be an object: {path.name}")
    return value


def require(value, expected, label):
    for key, wanted in expected.items():
        actual = value.get(key)
        if type(actual) is not type(wanted) or actual != wanted:
            raise ValueError(f"{label}: invalid {key}")


def run_lifecycle(result):
    if os.name != "nt":
        raise RuntimeError("Windows is required")

    class STARTUPINFO(ctypes.Structure):
        _fields_ = [("cb", W.DWORD), ("lpReserved", W.LPWSTR),
                    ("lpDesktop", W.LPWSTR), ("lpTitle", W.LPWSTR),
                    ("dwX", W.DWORD), ("dwY", W.DWORD),
                    ("dwXSize", W.DWORD), ("dwYSize", W.DWORD),
                    ("dwXCountChars", W.DWORD), ("dwYCountChars", W.DWORD),
                    ("dwFillAttribute", W.DWORD), ("dwFlags", W.DWORD),
                    ("wShowWindow", W.WORD), ("cbReserved2", W.WORD),
                    ("lpReserved2", ctypes.POINTER(W.BYTE)),
                    ("hStdInput", W.HANDLE), ("hStdOutput", W.HANDLE),
                    ("hStdError", W.HANDLE)]

    class PROCESSINFO(ctypes.Structure):
        _fields_ = [("hProcess", W.HANDLE), ("hThread", W.HANDLE),
                    ("dwProcessId", W.DWORD), ("dwThreadId", W.DWORD)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    signatures = {
        "GetSystemDirectoryW": ([W.LPWSTR, W.UINT], W.UINT),
        "CreateProcessW": ([W.LPCWSTR, W.LPWSTR, W.LPVOID, W.LPVOID,
                            W.BOOL, W.DWORD, W.LPVOID, W.LPCWSTR,
                            ctypes.POINTER(STARTUPINFO), ctypes.POINTER(PROCESSINFO)], W.BOOL),
        "ResumeThread": ([W.HANDLE], W.DWORD),
        "WaitForSingleObject": ([W.HANDLE, W.DWORD], W.DWORD),
        "TerminateProcess": ([W.HANDLE, W.UINT], W.BOOL),
        "GetExitCodeProcess": ([W.HANDLE, ctypes.POINTER(W.DWORD)], W.BOOL),
        "CloseHandle": ([W.HANDLE], W.BOOL),
    }
    for name, (arguments, returns) in signatures.items():
        function = getattr(kernel, name)
        function.argtypes, function.restype = arguments, returns
    buffer = ctypes.create_unicode_buffer(32768)
    length = kernel.GetSystemDirectoryW(buffer, len(buffer))
    if not length or length >= len(buffer):
        raise ctypes.WinError(ctypes.get_last_error())
    target = Path(buffer.value) / "notepad.exe"
    if not target.is_file():
        raise FileNotFoundError("System notepad.exe is unavailable")
    startup, process = STARTUPINFO(), PROCESSINFO()
    startup.cb = ctypes.sizeof(startup)
    result["failure_stage"] = "create_suspended"
    # Fixed OS path, no JSON-supplied executable, arguments, DLL or payload.
    if not kernel.CreateProcessW(str(target), None, None, None, False,
                                 0x00000004, None, None,
                                 ctypes.byref(startup), ctypes.byref(process)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        result.update(process_created=True, suspended_process_created=True,
                      child_pid=process.dwProcessId, process_id=process.dwProcessId,
                      process_created_at_utc=datetime.now(timezone.utc).isoformat(),
                      target_path=str(target), process_scope="created_process_handle_only")
        result["failure_stage"] = "resume"
        count = kernel.ResumeThread(process.hThread)
        if count == 0xFFFFFFFF:
            raise ctypes.WinError(ctypes.get_last_error())
        result["previous_suspend_count"] = count
        if count != 1:
            raise RuntimeError("Unexpected initial thread suspend count")
        result.update(process_resumed=True, resume_performed=True)
        result["failure_stage"] = "wait_and_cleanup"
        wait = kernel.WaitForSingleObject(process.hProcess, 2000)
        if wait == 258:
            if not kernel.TerminateProcess(process.hProcess, 0):
                raise ctypes.WinError(ctypes.get_last_error())
            result["cleanup_terminated_child"] = True
            wait = kernel.WaitForSingleObject(process.hProcess, 5000)
        if wait != 0:
            raise RuntimeError(f"Process exit not confirmed; wait status={wait}")
        code = W.DWORD()
        if not kernel.GetExitCodeProcess(process.hProcess, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        result.update(process_exited=True, process_terminated=True,
                      child_exit_code=code.value,
                      normal_exit_observed=not result["cleanup_terminated_child"])
        if not result["cleanup_terminated_child"] and code.value != 0:
            raise RuntimeError(f"Test process exited with code {code.value}")
    finally:
        # Use only the handle created above; never terminate by name or PID lookup.
        try:
            if kernel.WaitForSingleObject(process.hProcess, 0) == 258:
                if kernel.TerminateProcess(process.hProcess, 1):
                    result["cleanup_terminated_child"] = True
                    if kernel.WaitForSingleObject(process.hProcess, 5000) == 0:
                        result.update(process_exited=True, process_terminated=True)
                else:
                    result["cleanup_error"] = "Cannot terminate created test process"
        finally:
            kernel.CloseHandle(process.hThread)
            kernel.CloseHandle(process.hProcess)


def write_marker(path, result):
    # Replace the old result atomically, so a failed run cannot leave old success.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False, suffix=".tmp") as stream:
        temporary = Path(stream.name)
        try:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"
    parser.add_argument("--base", type=Path, default=base)
    parser.add_argument("--local-test", action="store_true")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--safe-mode", action="store_true",
                        help="Required explicit opt-in to the benign simulation")
    parser.add_argument("--restore-check", type=Path)
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    base = args.base.resolve()
    args.input = args.input or base / "payload_restored.json"
    args.output = args.output or base / "process_hollowing_completed.json"
    args.restore_check = args.restore_check or base / "restore_marker_check.json"
    args.config = args.config or base / "restored_from_zip" / "plusinject_sim.json"
    source, destination = args.input.resolve(), args.output.resolve()
    # Never overwrite the input, even on failure.
    if destination in (source, args.restore_check.resolve(), args.config.resolve()):
        print("ERROR: Input and output must be different paths.", file=sys.stderr)
        return 2
    result = {
        "status": "failed",
        "test_fixture": args.local_test,
        "cheiron_integration_verified": False,
        "module": "PLUSINJECT_SIMULATION",
        "simulation_only": True,
        "safe_mode": False,
        "input_validated": False,
        "injection_performed": False,
        "process_hollowing_performed": False,
        "suspend_performed": False,
        "resume_performed": False,
        "suspended_process_created": False,
        "process_resumed": False,
        "process_terminated": False,
        "cleanup_terminated_child": False,
        "normal_exit_observed": False,
        "target_process": "notepad.exe",
        "technique_id": "T1055.012",
        "reproduction_level": "partial",
        "next_procedure": None,
        "process_created": False,
        "process_exited": False,
        "child_pid": None,
        "child_exit_code": None,
        "next_module": None,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    try:
        # Invalidate previous success before validation or process creation.
        write_marker(destination, result)
        if not args.safe_mode:
            raise ValueError("Explicit --safe-mode is required")
        if args.local_test and base.name != "toughprogress_bas_localtest":
            raise ValueError("Local tests require the isolated local-test folder")
        result["failure_stage"] = "input_validation"
        payload = read_object(source)
        require(payload, {"status": "restored", "safe_mode": True,
                          "module": "ZIP_STAGE2_RESTORE_SIMULATION",
                          "next_module": "PLUSINJECT_SIMULATION"}, "payload")
        restore_check = read_object(args.restore_check)
        for label, value in (("payload", payload), ("restore check", restore_check)):
            if bool(value.get("test_fixture")) != args.local_test:
                raise ValueError(f"Local-test flag does not match {label}")
        require(restore_check, {
            "status": "success", "module": "RESTORE_MARKER_CHECK",
            "safe_mode": True, "ready_for_next_procedure": True}, "restore check")
        require(read_object(args.config), {
            "module": "PLUSINJECT_SIMULATION", "next_action": "PROCESS_HOLLOWING_TEST",
            "safe_mode": True, "target_process": "notepad.exe",
            "next_procedure": "TOUGHPROGRESS_CLIENT"}, "config")
        result["input_validated"] = True
        result["safe_mode"] = True

        run_lifecycle(result)
        result["status"] = "completed"
        result["next_module"] = "TOUGHPROGRESS_CLIENT"
        result["next_procedure"] = "TOUGHPROGRESS_CLIENT"
        result.pop("failure_stage", None)
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        result["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        result["timestamp"] = result["finished_at_utc"]
    try:
        write_marker(destination, result)
    except OSError as exc:
        print(f"ERROR: Cannot write result marker: {exc}", file=sys.stderr)
        return 3
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
