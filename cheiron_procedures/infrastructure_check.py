
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, quote
from urllib.request import Request, urlopen

# =====================================
# Procedure 1 - Infrastructure Check
# =====================================

# 결과 저장 경로
BASE = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"
BASE.mkdir(parents=True, exist_ok=True)

OUTPUT = BASE / "infrastructure_check.json"

# 검사 대상 URL
PAGE_URL = os.getenv(
    "PHISHING_PAGE_URL",
    "http://127.0.0.1:8080/index.html"
)

ZIP_URL = os.getenv(
    "TEST_ZIP_URL",
    "http://127.0.0.1:8080/files/출경세관신고목록.zip"
)

API_URL = os.getenv(
    "CALENDAR_API_URL",
    "http://127.0.0.1:8000"
)

TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "10"))


# 현재 시각
def timestamp():
    return datetime.now(timezone.utc).isoformat()


# 테스트 환경에서 허용된 URL인지 확인
def validate_url(url):
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Unsupported URL scheme")

    if not parsed.hostname:
        raise ValueError("Missing hostname")

    if parsed.username or parsed.password:
        raise ValueError("URL credentials are not permitted")

    # 로컬 테스트용 HTTP만 허용
    if parsed.scheme == "http":
        if parsed.hostname not in ("127.0.0.1", "localhost"):
            raise ValueError(
                "HTTP is only permitted for localhost"
            )


# 한글 경로를 HTTP 요청에 맞게 인코딩
def encode_url(url):
    parsed = urlparse(url)

    encoded_path = quote(
        parsed.path,
        safe="/%"
    )

    encoded_query = quote(
        parsed.query,
        safe="=&%/?"
    )

    return parsed._replace(
        path=encoded_path,
        query=encoded_query
    ).geturl()


# HTTP 상태 확인
def check_http(url, method="GET"):
    validate_url(url)

    encoded_url = encode_url(url)

    request = Request(
        encoded_url,
        method=method
    )

    # 테스트 URL 이외의 리다이렉트는 허용하지 않음
    with urlopen(request, timeout=TIMEOUT) as response:
        validate_url(response.geturl())

        if response.status != 200:
            raise RuntimeError(
                f"HTTP {response.status}: {url}"
            )

        if method == "GET":
            return response.read(65536)

        return b""


# 메인 실행 함수
def main():
    result = {
        "status": "failed",
        "module": "INFRASTRUCTURE_CHECK",
        "website": "unavailable",
        "zip_url": "unavailable",
        "calendar_api": "unavailable",
        "calendar_database": "unknown",
        "timestamp": timestamp(),
        "safe_mode": True
    }

    errors = []

    # ---------------------------------
    # 1. 피싱 페이지 접근 확인
    # ---------------------------------
    try:
        check_http(PAGE_URL)

        result["website"] = "available"

    except Exception as exc:
        errors.append(
            f"website: {exc}"
        )

    # ---------------------------------
    # 2. ZIP URL 접근 확인
    # ZIP 파일은 다운로드하지 않음
    # ---------------------------------
    try:
        check_http(
            ZIP_URL,
            method="HEAD"
        )

        result["zip_url"] = "available"

    except Exception as exc:
        errors.append(
            f"zip_url: {exc}"
        )

    # ---------------------------------
    # 3. Calendar API / DB 확인
    # ---------------------------------
    try:
        health_url = (
            API_URL.rstrip("/") + "/health"
        )

        response_data = check_http(
            health_url
        )

        data = json.loads(
            response_data.decode("utf-8")
        )

        if data.get("status") != "ok":
            raise RuntimeError(
                "Calendar API status is not ok"
            )

        result["calendar_api"] = "available"

        result["calendar_database"] = data.get(
            "database",
            "unknown"
        )

        if result["calendar_database"] != "ok":
            raise RuntimeError(
                "Calendar database status is not ok"
            )

    except Exception as exc:
        errors.append(
            f"calendar_api: {exc}"
        )

    # ---------------------------------
    # 4. 최종 결과 판정
    # ---------------------------------
    if not errors:
        result["status"] = "success"
    else:
        result["status"] = "failed"
        result["errors"] = errors

    # ---------------------------------
    # 5. 결과 JSON 저장
    # ---------------------------------
    OUTPUT.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    # 콘솔 출력
    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        )
    )

    # 성공 0 / 실패 1
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
