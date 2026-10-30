from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from datetime import UTC, datetime

from config import Settings

TEST_HOST = {"hostname": "TEST-PC", "os": "Windows 11", "username": "test-user"}


def request_json(method: str, url: str, token: str, payload: dict[str, object] | None = None) -> dict[str, object]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method=method,
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def build_result(command_type: str) -> dict[str, object]:
    if command_type == "GET_HOST_INFO":
        return {"hostname": TEST_HOST["hostname"], "os": TEST_HOST["os"]}
    if command_type == "GET_CURRENT_USER":
        return {"username": TEST_HOST["username"]}
    if command_type == "GET_CURRENT_TIME":
        return {"current_time": datetime.now(UTC).isoformat()}
    raise ValueError(f"허용되지 않은 테스트 명령: {command_type}")


def main() -> int:
    settings = Settings.from_env()
    parser = argparse.ArgumentParser(description="Calendar API 전체 흐름 검증용 가상 에이전트")
    parser.add_argument("--agent-id", default="victim-001")
    parser.add_argument("--base-url", default=f"http://{settings.host}:{settings.port}")
    parser.add_argument("--token", default=os.getenv("CALENDAR_API_TOKEN", settings.api_token))
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")

    try:
        registered = request_json(
            "POST",
            f"{base_url}/api/v1/register",
            args.token,
            {
                "agent_id": args.agent_id,
                "slot_date": settings.register_slot_date,
                "payload": TEST_HOST,
                "encoding": "plain-json",
            },
        )
        print("REGISTER 성공")
        print(json.dumps(registered, ensure_ascii=False, indent=2))

        response = request_json("GET", f"{base_url}/api/v1/commands/{args.agent_id}/next", args.token)
        command = response.get("command")
        if command is None:
            print("실행할 COMMAND가 없습니다. seed_command.py로 명령을 등록해 주세요.")
            return 0

        command_type = str(command["command_type"])
        output = build_result(command_type)
        result = request_json(
            "POST",
            f"{base_url}/api/v1/results",
            args.token,
            {
                "agent_id": args.agent_id,
                "command_id": command["command_id"],
                "success": True,
                "payload": output,
                "encoding": "plain-json",
            },
        )
        print("RESULT 반환 성공")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (urllib.error.HTTPError, urllib.error.URLError, ValueError) as error:
        if isinstance(error, urllib.error.HTTPError):
            detail = error.read().decode("utf-8", errors="replace")
            print(f"요청 실패: HTTP {error.code} {detail}")
        else:
            print(f"요청 실패: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
