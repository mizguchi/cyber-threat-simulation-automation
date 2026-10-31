import json
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
RESULT_DIR = Path(os.environ["TEMP"]) / "toughprogress_bas"

def read_json(name):
    return json.loads(
        (RESULT_DIR / name).read_text(encoding="utf-8")
    )

def run(*args):
    subprocess.run(args, cwd=BASE, check=True)

def main():
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    # 이전 실행의 결과를 성공으로 오인하지 않도록 삭제
    for name in ("dll_test_result.json", "payload_restored.json"):
        (RESULT_DIR / name).unlink(missing_ok=True)

    # 1. 독립적인 테스트 DLL 호출
    run(str(BASE / "TestDllRunner.exe"))

    dll = read_json("dll_test_result.json")

    assert dll["status"] == "success"
    assert dll["safe_mode"] is True
    assert dll["result"] == 8
    assert dll["execution_mode"] == "independent_test"

    print("[OK] 테스트 DLL 호출 검증")

    # 독립 DLL 테스트 성공 마커 생성
    run(sys.executable, str(BASE / "create_dll_marker.py"))

    dll_marker = read_json("dll_loaded.json")

    assert dll_marker["status"] == "success"
    assert dll_marker["safe_mode"] is True
    assert dll_marker["execution_mode"] == "independent_test"
    assert dll_marker["rundll32_loaded"] is False

    print("[OK] DLL 테스트 마커 검증")

    # 안전한 Stage2 JSON 암호화·복호화 검증
    run(sys.executable, str(BASE / "test_stage2_encryption.py"))

    encryption_dir = BASE / "tests" / "encryption_demo"

    assert (encryption_dir / "stage2_config.enc").is_file()

    encrypted_config = json.loads(
        (encryption_dir / "stage2_config_restored.json").read_text(
            encoding="utf-8"
        )
    )

    assert encrypted_config["safe_mode"] is True
    assert encrypted_config["process_injection"] is False

    print("[OK] Stage2 암호화·복호화 검증") 

    # 2. ZIP 내부 안전한 Stage2 설정 복원
    run(sys.executable, str(BASE / "restore_from_zip_sim.py"))

    restored = read_json("zip_restore_result.json")

    assert restored["status"] == "restored"
    assert restored["safe_mode"] is True

    print("[OK] Stage2 복원 검증")

    # 3. 검증 결과를 바탕으로 최종 마커 생성
    run(sys.executable, str(BASE / "finalize_zip_restore.py"))

    marker = read_json("payload_restored.json")

    assert marker["status"] == "restored"
    assert marker["safe_mode"] is True
    assert marker["next_module"] == "PLUSINJECT_SIMULATION"

    print("[SUCCESS] BAS 시뮬레이션 완료")
    print("마커:", RESULT_DIR / "payload_restored.json")

if __name__ == "__main__":
    main()