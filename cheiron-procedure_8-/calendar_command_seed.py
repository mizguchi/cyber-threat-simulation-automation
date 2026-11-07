from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


MODULE = "CALENDAR_COMMAND_SEED"
ALLOWED_COMMANDS = frozenset({"GET_HOST_INFO", "GET_CURRENT_USER", "GET_CURRENT_TIME"})


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def default_state_dir() -> Path:
    return Path(os.environ.get("TEMP") or os.environ.get("TMP") or ".") / "toughprogress_bas"


def read_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RuntimeError(f"필수 파일이 없습니다: {path}") from exc
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"JSON 파일을 읽을 수 없습니다: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise RuntimeError(f"JSON 최상위 값은 객체여야 합니다: {path}")
    return value


def write_object(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def post_json(url: str, token: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "TOUGHPROGRESS-BAS-Operator/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            value = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Calendar API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Calendar API 연결 실패: {exc.reason}") from exc
    if not isinstance(value, dict):
        raise RuntimeError("Calendar API 응답의 최상위 값은 객체여야 합니다.")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description="CHEIRON용 안전한 Calendar COMMAND 등록")
    parser.add_argument("--state-dir", default=str(default_state_dir()))
    parser.add_argument("--base-url", default=os.getenv("CALENDAR_API_URL", ""))
    parser.add_argument("--token", default=os.getenv("CALENDAR_API_TOKEN", ""))
    parser.add_argument("--agent-id", default=os.getenv("TOUGHPROGRESS_AGENT_ID", "victim-001"))
    parser.add_argument("--command", default=os.getenv("TOUGHPROGRESS_COMMAND", "GET_HOST_INFO"))
    parser.add_argument("--slot-date", default=os.getenv("COMMAND_SLOT_DATE", "2023-07-30"))
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()

    state_dir = Path(args.state_dir).expanduser().resolve()
    result_path = state_dir / "command_seed_result.json"
    result: dict[str, Any] = {
        "status": "failed",
        "module": MODULE,
        "agent_id": args.agent_id,
        "command_type": args.command,
        "safe_mode": True,
        "timestamp": utc_now(),
    }

    try:
        if not args.base_url.startswith(("http://", "https://")):
            raise RuntimeError("CALENDAR_API_URL은 http:// 또는 https://로 시작해야 합니다.")
        if not args.token:
            raise RuntimeError("CALENDAR_API_TOKEN이 필요합니다.")
        if args.command not in ALLOWED_COMMANDS:
            raise RuntimeError(f"허용되지 않은 COMMAND입니다: {args.command}")
        if args.timeout <= 0:
            raise RuntimeError("timeout은 0보다 커야 합니다.")

        registered = read_object(state_dir / "register_result.json")
        if registered.get("status") != "success" or registered.get("safe_mode") is not True:
            raise RuntimeError("register_result.json이 성공 상태가 아닙니다.")
        if registered.get("agent_id") != args.agent_id:
            raise RuntimeError("REGISTER와 COMMAND의 agent_id가 일치하지 않습니다.")

        response = post_json(
            f"{args.base_url.rstrip('/')}/api/v1/commands",
            args.token,
            {
                "agent_id": args.agent_id,
                "slot_date": args.slot_date,
                "command_type": args.command,
                "payload": {},
                "encoding": "plain-json",
            },
            args.timeout,
        )
        command_id = response.get("command_id")
        if not isinstance(command_id, str) or not command_id:
            raise RuntimeError("Calendar API 응답에 command_id가 없습니다.")
        if response.get("status") != "pending":
            raise RuntimeError("등록된 COMMAND가 pending 상태가 아닙니다.")

        result.update(
            status="success",
            command_id=command_id,
            command_status="pending",
            slot_date=args.slot_date,
            timestamp=utc_now(),
        )
        write_object(result_path, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:  # Procedure 실패를 JSON 증거로 남긴다.
        result.update(error=f"{type(exc).__name__}: {exc}", timestamp=utc_now())
        write_object(result_path, result)
        print(json.dumps(result, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
