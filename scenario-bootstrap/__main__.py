"""Self-contained CHEIRON bootstrap for the safe TOUGHPROGRESS BAS lab."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen
import zipfile


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_json(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    os.replace(temporary, path)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_extract(archive_path: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=False)
    root = destination.resolve()

    with zipfile.ZipFile(archive_path) as archive:
        for entry in archive.infolist():
            name = entry.filename.replace("\\", "/")
            parts = PurePosixPath(name).parts
            mode = entry.external_attr >> 16

            if (
                not name
                or name.startswith("/")
                or any(part in {"", ".", ".."} for part in parts)
                or (parts and ":" in parts[0])
                or stat.S_ISLNK(mode)
            ):
                raise ValueError(f"Unsafe archive entry: {name!r}")

            target = destination.joinpath(*parts).resolve()
            try:
                target.relative_to(root)
            except ValueError as error:
                raise ValueError(f"Archive path escapes destination: {name!r}") from error

            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue

            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)


def verify_manifest(root: Path) -> int:
    manifest_path = root / "package_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))

    if not isinstance(manifest, dict):
        raise ValueError("Package manifest must be an object")
    if manifest.get("package") != "TOUGHPROGRESS_INFRASTRUCTURE":
        raise ValueError("Unexpected infrastructure package name")
    if manifest.get("safe_mode") is not True:
        raise ValueError("Infrastructure package safe_mode must be true")

    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Package manifest has no files")

    verified = 0
    resolved_root = root.resolve()

    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid package manifest entry")

        name = entry.get("name")
        expected_hash = entry.get("sha256")
        expected_size = entry.get("size")
        if not isinstance(name, str) or not isinstance(expected_hash, str):
            raise ValueError("Invalid package manifest fields")

        target = root.joinpath(*PurePosixPath(name).parts).resolve()
        try:
            target.relative_to(resolved_root)
        except ValueError as error:
            raise ValueError(f"Manifest path escapes package root: {name}") from error

        if not target.is_file():
            raise FileNotFoundError(f"Manifest file is missing: {name}")
        if target.stat().st_size != int(expected_size):
            raise ValueError(f"Manifest size mismatch: {name}")
        if sha256(target).lower() != expected_hash.lower():
            raise ValueError(f"Manifest SHA-256 mismatch: {name}")
        verified += 1

    return verified


def endpoint_available(url: str, timeout: float = 3.0) -> bool:
    try:
        with urlopen(url, timeout=timeout) as response:
            return 200 <= response.status < 400
    except (OSError, URLError, ValueError):
        return False


def wait_for_endpoint(url: str, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if endpoint_available(url):
            return True
        time.sleep(0.5)
    return False


def detached_flags() -> int:
    if os.name != "nt":
        return 0
    return (
        getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        | getattr(subprocess, "DETACHED_PROCESS", 0)
    )


def start_detached(
    command: list[str],
    cwd: Path,
    environment: dict[str, str],
    stdout_path: Path,
    stderr_path: Path,
) -> subprocess.Popen[bytes]:
    stdout_path.parent.mkdir(parents=True, exist_ok=True)
    stdout_stream = stdout_path.open("ab", buffering=0)
    stderr_stream = stderr_path.open("ab", buffering=0)
    try:
        process = subprocess.Popen(
            command,
            cwd=str(cwd),
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=stdout_stream,
            stderr=stderr_stream,
            close_fds=True,
            creationflags=detached_flags(),
        )
    finally:
        stdout_stream.close()
        stderr_stream.close()
    return process


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare and start the safe TOUGHPROGRESS BAS infrastructure."
    )
    parser.add_argument("--web-port", type=int, default=8080)
    parser.add_argument("--api-port", type=int, default=8000)
    parser.add_argument("--api-token", required=True)
    parser.add_argument("--timeout", type=float, default=30.0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if os.name != "nt":
        raise RuntimeError("Scenario Bootstrap supports Windows only")
    if not (1 <= args.web_port <= 65535 and 1 <= args.api_port <= 65535):
        raise ValueError("Server port is outside the valid range")
    if args.web_port == args.api_port:
        raise ValueError("Web and Calendar API ports must be different")
    if not args.api_token.strip():
        raise ValueError("Calendar API token is empty")
    if args.timeout <= 0:
        raise ValueError("Timeout must be positive")

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    temp_root = Path(os.environ.get("TEMP", "")).resolve()
    if not temp_root.is_dir():
        raise RuntimeError("Windows TEMP directory is unavailable")

    state_root = temp_root / "toughprogress_bas"
    infrastructure_root = temp_root / f"toughprogress_infrastructure_{run_id}"
    result_path = state_root / "bootstrap_result.json"
    scenario_start_path = state_root / "scenario_started.json"

    result: dict[str, object] = {
        "status": "failed",
        "module": "SCENARIO_BOOTSTRAP",
        "run_id": run_id,
        "timestamp": utc_now(),
        "safe_mode": True,
        "infrastructure_root": str(infrastructure_root),
        "state_root": str(state_root),
        "python_version": sys.version.split()[0],
        "verified_package_files": 0,
        "web_server_started_by_bootstrap": False,
        "calendar_api_started_by_bootstrap": False,
        "web_server_pid": None,
        "calendar_api_pid": None,
    }

    web_process: subprocess.Popen[bytes] | None = None
    api_process: subprocess.Popen[bytes] | None = None

    try:
        state_root.mkdir(parents=True, exist_ok=True)

        archive_path = Path(sys.argv[0]).resolve()
        if not zipfile.is_zipfile(archive_path):
            raise ValueError("Uploaded bootstrap file is not a valid Python ZIP application")

        safe_extract(archive_path, infrastructure_root)
        verified_count = verify_manifest(infrastructure_root)
        result["verified_package_files"] = verified_count

        bas_source = infrastructure_root / "bas"
        web_root = infrastructure_root / "phishing-web"
        api_root = infrastructure_root / "calendar_api"

        required_paths = (
            web_root / "index.html",
            web_root / "files" / "출경세관신고목록.zip",
            api_root / "app.py",
            api_root / ".deps",
            bas_source / "toughprogress_client.py",
        )
        for required_path in required_paths:
            if not required_path.exists():
                raise FileNotFoundError(f"Required component is missing: {required_path}")

        for source in bas_source.iterdir():
            if source.is_file():
                shutil.copy2(source, state_root / source.name)

        save_json(
            scenario_start_path,
            {
                "started_at_utc": utc_now(),
                "run_id": run_id,
                "module": "SCENARIO_BOOTSTRAP",
            },
        )

        child_environment = os.environ.copy()
        dependencies = str(api_root / ".deps")
        existing_python_path = child_environment.get("PYTHONPATH", "")
        child_environment["PYTHONPATH"] = (
            dependencies
            if not existing_python_path
            else dependencies + os.pathsep + existing_python_path
        )
        child_environment["PYTHONUTF8"] = "1"
        child_environment["PYTHONIOENCODING"] = "utf-8"

        dependency_check = subprocess.run(
            [sys.executable, "-c", "import fastapi, pydantic, uvicorn, jinja2"],
            env=child_environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=args.timeout,
            check=False,
        )
        if dependency_check.returncode != 0:
            detail = dependency_check.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"Calendar API dependencies are unavailable: {detail}")

        web_url = f"http://127.0.0.1:{args.web_port}/index.html"
        zip_url = (
            f"http://127.0.0.1:{args.web_port}/files/"
            "%EC%B6%9C%EA%B2%BD%EC%84%B8%EA%B4%80%EC%8B%A0%EA%B3%A0%EB%AA%A9%EB%A1%9D.zip"
        )
        api_base_url = f"http://127.0.0.1:{args.api_port}"
        health_url = f"{api_base_url}/health"

        if not endpoint_available(web_url):
            web_process = start_detached(
                [
                    sys.executable,
                    "-m",
                    "http.server",
                    str(args.web_port),
                    "--bind",
                    "127.0.0.1",
                ],
                web_root,
                child_environment,
                infrastructure_root / "web_server.stdout.log",
                infrastructure_root / "web_server.stderr.log",
            )
            result["web_server_started_by_bootstrap"] = True
            result["web_server_pid"] = web_process.pid

        if not wait_for_endpoint(web_url, args.timeout):
            raise RuntimeError("Phishing web server did not become ready")
        if not endpoint_available(zip_url):
            raise RuntimeError("Test ZIP is unavailable from the phishing web server")

        api_environment = child_environment.copy()
        api_environment.update(
            {
                "CALENDAR_API_HOST": "127.0.0.1",
                "CALENDAR_API_PORT": str(args.api_port),
                "CALENDAR_API_TOKEN": args.api_token,
                "CALENDAR_DB_PATH": str(api_root / "calendar.db"),
                "REGISTER_SLOT_DATE": "2023-05-30",
                "COMMAND_SLOT_DATES": "2023-07-30,2023-07-31,2023-08-01",
            }
        )

        if not endpoint_available(health_url):
            api_process = start_detached(
                [sys.executable, "app.py"],
                api_root,
                api_environment,
                infrastructure_root / "calendar_api.stdout.log",
                infrastructure_root / "calendar_api.stderr.log",
            )
            result["calendar_api_started_by_bootstrap"] = True
            result["calendar_api_pid"] = api_process.pid

        if not wait_for_endpoint(health_url, args.timeout):
            raise RuntimeError("Calendar API did not become ready")

        result.update(
            status="success",
            timestamp=utc_now(),
            phishing_page_url=web_url,
            test_zip_url=zip_url,
            calendar_api_url=api_base_url,
            calendar_operator_url=f"{api_base_url}/operator",
        )
        save_json(result_path, result)

        print("[SUCCESS] Scenario Bootstrap completed")
        print(f"Run ID: {run_id}")
        print(f"Verified package files: {verified_count}")
        print(f"Phishing page: {web_url}")
        print(f"Calendar API: {api_base_url}")
        print(f"Calendar Operator: {api_base_url}/operator")
        return 0

    except Exception as error:
        for process in (web_process, api_process):
            if process is not None and process.poll() is None:
                try:
                    process.terminate()
                except OSError:
                    pass

        result["timestamp"] = utc_now()
        result["error"] = f"{type(error).__name__}: {error}"
        save_json(result_path, result)
        print(result["error"], file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
