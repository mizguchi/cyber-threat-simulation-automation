from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request

from config import Settings


def post_json(url: str, token: str, payload: dict[str, object]) -> dict[str, object]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    settings = Settings.from_env()
    parser = argparse.ArgumentParser(description="안전한 테스트 COMMAND 등록")
    parser.add_argument("--agent-id", default="victim-001")
    parser.add_argument("--command", choices=settings.allowed_commands, default="GET_HOST_INFO")
    parser.add_argument("--slot-date", default=settings.command_slot_dates[0])
    parser.add_argument("--base-url", default=f"http://{settings.host}:{settings.port}")
    parser.add_argument("--token", default=os.getenv("CALENDAR_API_TOKEN", settings.api_token))
    args = parser.parse_args()

    try:
        result = post_json(
            f"{args.base_url.rstrip('/')}/api/v1/commands",
            args.token,
            {
                "agent_id": args.agent_id,
                "slot_date": args.slot_date,
                "command_type": args.command,
                "payload": {},
                "encoding": "plain-json",
            },
        )
    except urllib.error.HTTPError as error:
        print(f"COMMAND 등록 실패: HTTP {error.code} {error.read().decode('utf-8', errors='replace')}")
        return 1
    except urllib.error.URLError as error:
        print(f"Calendar API 연결 실패: {error.reason}")
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
