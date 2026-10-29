import json
import os
from pathlib import Path

BASE_DIR = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"

RESULT_PATH = BASE_DIR / "restore_simulation_result.json"
MARKER_PATH = BASE_DIR / "payload_restored.json"


def main():
    # Remove a marker from an earlier successful run.
    if MARKER_PATH.exists():
        MARKER_PATH.unlink()

    if not RESULT_PATH.is_file():
        print("오류: 복원 결과 파일이 없습니다.")
        return

    result = json.loads(RESULT_PATH.read_text(encoding="utf-8"))

    if (
        result.get("status") != "restored"
        or result.get("safe_mode") is not True
        or result.get("checked_hashes") != 2
        or result.get("errors") != []
    ):
        print("오류: 복원 검증이 완료되지 않았습니다.")
        return

    marker = {
        "status": "restored",
        "module": "STAGE2_RESTORE_SIMULATION",
        "next_module": "PLUSINJECT_SIMULATION",
        "safe_mode": True
    }

    MARKER_PATH.write_text(
        json.dumps(marker, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    print("복원 성공 마커 생성 완료")
    print("마커 파일:", MARKER_PATH)


if __name__ == "__main__":
    main()
