#!/usr/bin/env python3
"""Open the local Calendar BAS operator page in the Windows default browser."""

from __future__ import annotations

import ipaddress
import json
import os
import sys
import urllib.parse
import urllib.request
import webbrowser
from datetime import UTC, datetime
from pathlib import Path


BASE = Path(os.environ.get("TEMP") or os.environ.get("TMP") or ".") / "toughprogress_bas"
OUTPUT = BASE / "calendar_operator_display.json"
MODULE = "CALENDAR_OPERATOR_DISPLAY"


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def write_result(value: dict) -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    print(json.dumps(value, ensure_ascii=True, indent=2))


def validate_local_url(url: str) -> None:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Invalid Calendar operator URL")
    if parsed.username or parsed.password:
        raise ValueError("Credentials must not be embedded in the URL")
    host = parsed.hostname
    if host == "localhost":
        return
    try:
        if not ipaddress.ip_address(host).is_loopback:
            raise ValueError("Calendar operator display is limited to a loopback URL")
    except ValueError as exc:
        raise ValueError("Calendar operator display is limited to a loopback URL") from exc


def main() -> int:
    result = {
        "status": "failed",
        "module": MODULE,
        "operator_url": None,
        "url_accessible": False,
        "browser_launch_requested": False,
        "browser_display_confirmed": False,
        "safe_mode": True,
        "timestamp": utc_now(),
    }
    try:
        if os.name != "nt":
            raise RuntimeError("This procedure requires Windows")
        url = os.getenv("CALENDAR_OPERATOR_URL", "http://127.0.0.1:8000/operator").strip()
        result["operator_url"] = url
        validate_local_url(url)
        timeout = float(os.getenv("BROWSER_LAUNCH_TIMEOUT", "10"))
        if not 1 <= timeout <= 60:
            raise ValueError("BROWSER_LAUNCH_TIMEOUT must be between 1 and 60 seconds")
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "CHEIRON-BAS-Operator-Display/1.0"},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status != 200:
                raise RuntimeError(f"Operator page returned HTTP {response.status}")
            response.read(512)
        result["url_accessible"] = True
        accepted = bool(webbrowser.open(url, new=2, autoraise=True))
        result.update(
            status="success",
            browser_launch_requested=True,
            browser_launch_accepted=accepted,
            timestamp=utc_now(),
        )
        write_result(result)
        return 0
    except Exception as exc:
        result.update(error=f"{type(exc).__name__}: {exc}", timestamp=utc_now())
        write_result(result)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
