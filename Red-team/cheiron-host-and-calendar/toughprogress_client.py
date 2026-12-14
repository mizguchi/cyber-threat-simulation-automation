from __future__ import annotations

import argparse
import getpass
import json
import os
import platform
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable


MODULE = "TOUGHPROGRESS_CLIENT"
FIXED_ALLOWED_COMMANDS = frozenset(
    {
        "GET_HOST_INFO",
        "GET_CURRENT_USER",
        "GET_CURRENT_TIME",
    }
)
MARKER_NAMES = (
    "register_result.json",
    "command_received.json",
    "command_result.json",
    "result_submitted.json",
    "toughprogress_ready.json",
    "toughprogress_client_error.json",
)


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def default_state_dir() -> Path:
    temp_root = Path(os.environ.get("TEMP") or os.environ.get("TMP") or ".")
    return temp_root / "toughprogress_bas"


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ClientError(f"필수 파일이 없습니다: {path}") from exc
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ClientError(f"JSON 파일을 읽을 수 없습니다: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ClientError(f"JSON 최상위 값은 객체여야 합니다: {path}")
    return value


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


class ClientError(RuntimeError):
    pass


@dataclass(frozen=True)
class ClientSettings:
    base_url: str
    token: str
    agent_id: str
    register_slot_date: str
    timeout: float
    poll_attempts: int
    poll_interval: float
    state_dir: Path
    host_info_path: Path
    restored_config_path: Path


def normalize_base_url(value: str) -> str:
    value = value.strip().rstrip("/")
    if not value.startswith(("http://", "https://")):
        raise ClientError("CALENDAR_API_URL은 http:// 또는 https://로 시작해야 합니다.")
    return value


def load_restored_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    config = read_json(path)
    if config.get("module") != MODULE:
        raise ClientError("toughprogress_config.json의 module 값이 올바르지 않습니다.")
    if config.get("safe_mode") is not True:
        raise ClientError("toughprogress_config.json의 safe_mode가 true가 아닙니다.")
    configured = config.get("allowed_commands", [])
    if not isinstance(configured, list) or not all(isinstance(item, str) for item in configured):
        raise ClientError("allowed_commands 형식이 올바르지 않습니다.")
    if not set(configured).issubset(FIXED_ALLOWED_COMMANDS):
        raise ClientError("설정 파일에 허용되지 않은 COMMAND가 포함되어 있습니다.")
    return config


def build_settings(args: argparse.Namespace, *, require_api: bool = True) -> ClientSettings:
    state_dir = Path(args.state_dir).expanduser().resolve()
    restored_config_path = Path(
        args.config_path or state_dir / "restored_from_zip" / "toughprogress_config.json"
    ).expanduser().resolve()
    restored_config = load_restored_config(restored_config_path)

    base_url_value = (
        args.base_url
        or os.getenv("CALENDAR_API_URL")
        or str(restored_config.get("calendar_api_url") or "")
    )
    if not base_url_value and require_api:
        raise ClientError("CALENDAR_API_URL 또는 --base-url이 필요합니다.")
    if not base_url_value:
        base_url_value = "http://127.0.0.1"

    token = args.token or os.getenv("CALENDAR_API_TOKEN", "")
    if not token and require_api:
        raise ClientError("CALENDAR_API_TOKEN 또는 --token이 필요합니다.")
    if not token:
        token = "not-used"

    if args.poll_attempts < 1:
        raise ClientError("poll-attempts는 1 이상이어야 합니다.")
    if args.poll_interval < 0:
        raise ClientError("poll-interval은 0 이상이어야 합니다.")
    if args.timeout <= 0:
        raise ClientError("timeout은 0보다 커야 합니다.")

    return ClientSettings(
        base_url=normalize_base_url(base_url_value),
        token=token,
        agent_id=args.agent_id or os.getenv("TOUGHPROGRESS_AGENT_ID", "victim-001"),
        register_slot_date=args.register_slot_date
        or os.getenv("REGISTER_SLOT_DATE", "2023-05-30"),
        timeout=args.timeout,
        poll_attempts=args.poll_attempts,
        poll_interval=args.poll_interval,
        state_dir=state_dir,
        host_info_path=Path(args.host_info_path or state_dir / "host_info.json")
        .expanduser()
        .resolve(),
        restored_config_path=restored_config_path,
    )


def request_json(
    settings: ClientSettings,
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{settings.base_url}{path}",
        data=body,
        headers={
            "Authorization": f"Bearer {settings.token}",
            "Content-Type": "application/json",
            "User-Agent": "TOUGHPROGRESS-BAS-Client/1.0",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=settings.timeout) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise ClientError(f"Calendar API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise ClientError(f"Calendar API 연결 실패: {exc.reason}") from exc
    except TimeoutError as exc:
        raise ClientError("Calendar API 요청 시간이 초과되었습니다.") from exc

    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ClientError("Calendar API가 올바른 JSON을 반환하지 않았습니다.") from exc
    if not isinstance(value, dict):
        raise ClientError("Calendar API 응답의 최상위 값은 객체여야 합니다.")
    return value


def validate_host_info(settings: ClientSettings) -> dict[str, Any]:
    data = read_json(settings.host_info_path)
    if data.get("status") not in (None, "success"):
        raise ClientError("host_info.json의 status가 success가 아닙니다.")
    if data.get("safe_mode") is not True:
        raise ClientError("host_info.json의 safe_mode가 true가 아닙니다.")
    if data.get("agent_id") not in (None, settings.agent_id):
        raise ClientError("host_info.json의 agent_id가 현재 클라이언트와 일치하지 않습니다.")

    payload = data.get("payload", data)
    if not isinstance(payload, dict):
        raise ClientError("host_info.json의 payload 형식이 올바르지 않습니다.")

    required = ("hostname", "os", "username")
    missing = [name for name in required if not isinstance(payload.get(name), str) or not payload[name]]
    if missing:
        raise ClientError(f"host_info.json 필수 항목 누락: {', '.join(missing)}")
    return {name: payload[name] for name in required}


def action_check(settings: ClientSettings) -> None:
    response = request_json(settings, "GET", "/health")
    if response.get("status") != "ok" or response.get("database") != "ok":
        raise ClientError("Calendar API 또는 데이터베이스 상태가 정상이 아닙니다.")
    write_json(
        settings.state_dir / "toughprogress_client_check.json",
        {
            "status": "success",
            "module": MODULE,
            "calendar_api": "available",
            "database": "ok",
            "agent_id": settings.agent_id,
            "timestamp": utc_now(),
            "safe_mode": True,
        },
    )
    print("[SUCCESS] TOUGHPROGRESS client environment check completed")


def action_register(settings: ClientSettings) -> None:
    host_payload = validate_host_info(settings)
    response = request_json(
        settings,
        "POST",
        "/api/v1/register",
        {
            "agent_id": settings.agent_id,
            "slot_date": settings.register_slot_date,
            "payload": host_payload,
            "encoding": "plain-json",
        },
    )
    if response.get("status") != "registered" or response.get("agent_id") != settings.agent_id:
        raise ClientError("REGISTER 응답이 예상한 형식과 일치하지 않습니다.")
    marker = {
        "status": "success",
        "module": "CALENDAR_REGISTER",
        "event_id": response.get("event_id"),
        "event_type": "REGISTER",
        "agent_id": settings.agent_id,
        "calendar_status": "registered",
        "timestamp": utc_now(),
        "safe_mode": True,
    }
    write_json(settings.state_dir / "register_result.json", marker)
    print("[SUCCESS] REGISTER event submitted")


def action_poll(settings: ClientSettings) -> None:
    command: dict[str, Any] | None = None
    for attempt in range(1, settings.poll_attempts + 1):
        response = request_json(
            settings,
            "GET",
            f"/api/v1/commands/{settings.agent_id}/next",
        )
        candidate = response.get("command")
        if candidate is not None:
            if not isinstance(candidate, dict):
                raise ClientError("COMMAND 응답 형식이 올바르지 않습니다.")
            command = candidate
            break
        if attempt < settings.poll_attempts and settings.poll_interval:
            time.sleep(settings.poll_interval)

    if command is None:
        write_json(
            settings.state_dir / "command_received.json",
            {
                "status": "no_command",
                "module": "CALENDAR_COMMAND_POLL",
                "agent_id": settings.agent_id,
                "attempts": settings.poll_attempts,
                "timestamp": utc_now(),
                "safe_mode": True,
            },
        )
        raise ClientError("조회 가능한 COMMAND가 없습니다.")

    command_type = command.get("command_type")
    command_id = command.get("command_id")
    if command_type not in FIXED_ALLOWED_COMMANDS:
        raise ClientError(f"허용되지 않은 COMMAND 수신: {command_type}")
    if not isinstance(command_id, str) or not command_id:
        raise ClientError("COMMAND에 command_id가 없습니다.")
    if command.get("agent_id") != settings.agent_id:
        raise ClientError("COMMAND의 agent_id가 현재 클라이언트와 일치하지 않습니다.")

    write_json(
        settings.state_dir / "command_received.json",
        {
            "status": "success",
            "module": "CALENDAR_COMMAND_POLL",
            "agent_id": settings.agent_id,
            "command_id": command_id,
            "command_type": command_type,
            "calendar_status": command.get("status"),
            "payload": command.get("payload", {}),
            "timestamp": utc_now(),
            "safe_mode": True,
        },
    )
    print(f"[SUCCESS] COMMAND received: {command_type}")


def command_get_host_info(_: ClientSettings) -> dict[str, Any]:
    return {
        "hostname": platform.node(),
        "os": platform.platform(),
    }


def command_get_current_user(_: ClientSettings) -> dict[str, Any]:
    return {"username": getpass.getuser()}


def command_get_current_time(_: ClientSettings) -> dict[str, Any]:
    return {"current_time": utc_now()}


COMMAND_HANDLERS: dict[str, Callable[[ClientSettings], dict[str, Any]]] = {
    "GET_HOST_INFO": command_get_host_info,
    "GET_CURRENT_USER": command_get_current_user,
    "GET_CURRENT_TIME": command_get_current_time,
}


def action_execute(settings: ClientSettings) -> None:
    received = read_json(settings.state_dir / "command_received.json")
    if received.get("status") != "success" or received.get("safe_mode") is not True:
        raise ClientError("command_received.json이 실행 가능한 상태가 아닙니다.")
    if received.get("agent_id") != settings.agent_id:
        raise ClientError("수신 COMMAND의 agent_id가 일치하지 않습니다.")

    command_type = received.get("command_type")
    handler = COMMAND_HANDLERS.get(str(command_type))
    if handler is None:
        raise ClientError(f"허용되지 않은 COMMAND 실행 요청: {command_type}")

    try:
        payload = handler(settings)
        success = True
        error = None
    except Exception as exc:  # 제한된 내부 함수의 결과를 실패 마커로 변환한다.
        payload = {"error": str(exc)}
        success = False
        error = str(exc)

    marker = {
        "status": "success" if success else "failed",
        "module": "SAFE_COMMAND_EXECUTION",
        "agent_id": settings.agent_id,
        "command_id": received.get("command_id"),
        "command_type": command_type,
        "success": success,
        "payload": payload,
        "shell_executed": False,
        "timestamp": utc_now(),
        "safe_mode": True,
    }
    if error:
        marker["error"] = error
    write_json(settings.state_dir / "command_result.json", marker)
    if not success:
        raise ClientError(f"안전한 COMMAND 실행 실패: {error}")
    print(f"[SUCCESS] Allowlisted COMMAND executed: {command_type}")


def action_result(settings: ClientSettings) -> None:
    result = read_json(settings.state_dir / "command_result.json")
    if result.get("safe_mode") is not True:
        raise ClientError("command_result.json의 safe_mode가 true가 아닙니다.")
    if result.get("agent_id") != settings.agent_id:
        raise ClientError("COMMAND 결과의 agent_id가 일치하지 않습니다.")
    command_id = result.get("command_id")
    if not isinstance(command_id, str) or not command_id:
        raise ClientError("COMMAND 결과에 command_id가 없습니다.")

    response = request_json(
        settings,
        "POST",
        "/api/v1/results",
        {
            "agent_id": settings.agent_id,
            "command_id": command_id,
            "success": bool(result.get("success")),
            "payload": result.get("payload", {}),
            "encoding": "plain-json",
        },
    )
    expected_status = "completed" if result.get("success") is True else "failed"
    if response.get("status") != expected_status:
        raise ClientError("RESULT 응답 상태가 로컬 실행 결과와 일치하지 않습니다.")

    submitted = {
        "status": "success",
        "module": "CALENDAR_RESULT",
        "event_id": response.get("event_id"),
        "event_type": "RESULT",
        "agent_id": settings.agent_id,
        "command_id": command_id,
        "command_type": result.get("command_type"),
        "calendar_status": response.get("status"),
        "duplicate": bool(response.get("duplicate", False)),
        "timestamp": utc_now(),
        "safe_mode": True,
    }
    write_json(settings.state_dir / "result_submitted.json", submitted)
    write_json(
        settings.state_dir / "toughprogress_ready.json",
        {
            "status": "completed",
            "module": MODULE,
            "agent_id": settings.agent_id,
            "command_id": command_id,
            "calendar_flow": "REGISTER-COMMAND-RESULT",
            "calendar_connected": True,
            "timestamp": utc_now(),
            "safe_mode": True,
        },
    )
    print("[SUCCESS] RESULT event submitted")


def action_cleanup(settings: ClientSettings) -> None:
    removed: list[str] = []
    for name in MARKER_NAMES + ("toughprogress_client_check.json",):
        path = settings.state_dir / name
        try:
            path.unlink()
            removed.append(name)
        except FileNotFoundError:
            continue
    print(f"[SUCCESS] TOUGHPROGRESS client markers removed: {len(removed)}")


def action_run_all(settings: ClientSettings) -> None:
    action_check(settings)
    action_register(settings)
    action_poll(settings)
    action_execute(settings)
    action_result(settings)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="TOUGHPROGRESS Calendar C2 흐름을 안전하게 재현하는 CHEIRON BAS 클라이언트"
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="Calendar API와 설정 확인")
    action.add_argument("--register", action="store_true", help="REGISTER 이벤트 전송")
    action.add_argument("--poll", action="store_true", help="다음 COMMAND 조회")
    action.add_argument("--execute", action="store_true", help="허용된 안전 COMMAND 실행")
    action.add_argument("--result", action="store_true", help="RESULT 이벤트 반환")
    action.add_argument("--run-all", action="store_true", help="전체 클라이언트 흐름 실행")
    action.add_argument("--cleanup", action="store_true", help="클라이언트 마커 정리")

    parser.add_argument("--base-url", help="Calendar API 기본 URL")
    parser.add_argument("--token", help="테스트용 Bearer 토큰(환경변수 사용 권장)")
    parser.add_argument("--agent-id", help="테스트 에이전트 ID")
    parser.add_argument("--register-slot-date", help="REGISTER 시뮬레이션 날짜")
    parser.add_argument("--timeout", type=float, default=10.0, help="HTTP 제한 시간(초)")
    parser.add_argument("--poll-attempts", type=int, default=3, help="COMMAND 조회 횟수")
    parser.add_argument("--poll-interval", type=float, default=1.0, help="COMMAND 조회 간격(초)")
    parser.add_argument("--state-dir", default=str(default_state_dir()), help="마커 저장 경로")
    parser.add_argument("--host-info-path", help="host_info.json 경로")
    parser.add_argument("--config-path", help="복원된 toughprogress_config.json 경로")
    return parser


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    args = build_parser().parse_args()
    try:
        settings = build_settings(
            args,
            require_api=not (args.execute or args.cleanup),
        )
        actions: list[tuple[bool, Callable[[ClientSettings], None]]] = [
            (args.check, action_check),
            (args.register, action_register),
            (args.poll, action_poll),
            (args.execute, action_execute),
            (args.result, action_result),
            (args.run_all, action_run_all),
            (args.cleanup, action_cleanup),
        ]
        next(function for selected, function in actions if selected)(settings)
        return 0
    except (ClientError, OSError, ValueError, KeyError) as exc:
        state_dir = Path(args.state_dir).expanduser().resolve()
        write_json(
            state_dir / "toughprogress_client_error.json",
            {
                "status": "failed",
                "module": MODULE,
                "error": str(exc),
                "timestamp": utc_now(),
                "safe_mode": True,
            },
        )
        print(f"[FAILED] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


