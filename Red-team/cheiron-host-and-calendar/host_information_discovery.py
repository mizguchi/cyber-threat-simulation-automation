from __future__ import annotations

import argparse
import getpass
import json
import os
import platform
import socket
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


MODULE = "HOST_INFORMATION_DISCOVERY"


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


def validate_previous_stage(state_dir: Path) -> None:
    marker = read_object(state_dir / "process_hollowing_completed.json")
    required = {
        "status": "completed",
        "module": "PLUSINJECT_SIMULATION",
        "safe_mode": True,
        "injection_performed": False,
    }
    for key, expected in required.items():
        if marker.get(key) != expected:
            raise RuntimeError(f"process_hollowing_completed.json의 {key} 값이 올바르지 않습니다.")


def main() -> int:
    parser = argparse.ArgumentParser(description="CHEIRON용 최소 Windows 호스트 정보 수집")
    parser.add_argument("--state-dir", default=str(default_state_dir()))
    parser.add_argument("--agent-id", default=os.getenv("TOUGHPROGRESS_AGENT_ID", "victim-001"))
    parser.add_argument(
        "--skip-previous-check",
        action="store_true",
        help="독립 개발 테스트에서만 이전 Procedure 검사를 생략",
    )
    args = parser.parse_args()

    state_dir = Path(args.state_dir).expanduser().resolve()
    result_path = state_dir / "host_info.json"
    result: dict[str, Any] = {
        "status": "failed",
        "module": MODULE,
        "agent_id": args.agent_id,
        "technique_id": "T1082",
        "safe_mode": True,
        "timestamp": utc_now(),
    }

    try:
        if not args.skip_previous_check:
            validate_previous_stage(state_dir)
        payload = {
            "hostname": socket.gethostname(),
            "os": f"{platform.system()} {platform.release()}",
            "username": getpass.getuser(),
        }
        if not all(isinstance(value, str) and value.strip() for value in payload.values()):
            raise RuntimeError("필수 호스트 정보를 수집하지 못했습니다.")
        result.update(status="success", payload=payload, timestamp=utc_now())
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
