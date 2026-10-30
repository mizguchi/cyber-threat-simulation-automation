from __future__ import annotations

import argparse
from pathlib import Path

from config import Settings
from database import init_db


def main() -> int:
    settings = Settings.from_env()
    parser = argparse.ArgumentParser(description="Calendar BAS 테스트 데이터 초기화")
    parser.add_argument("--yes", action="store_true", help="확인 질문 없이 초기화")
    args = parser.parse_args()
    db_path: Path = settings.db_path

    if not args.yes:
        answer = input(f"테스트 데이터베이스를 초기화할까요? [{db_path}] (y/N): ").strip().lower()
        if answer != "y":
            print("취소했습니다.")
            return 0

    if db_path.exists():
        db_path.unlink()
    init_db(db_path)
    print(f"초기화 완료: {db_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
