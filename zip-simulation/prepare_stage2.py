import hashlib
import json
import os
from pathlib import Path

BASE_DIR = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"
STAGE2_DIR = BASE_DIR / "stage2"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def save_json(path, data):
    content = (
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")

    path.write_bytes(content)
    return sha256(content)


def main():
    STAGE2_DIR.mkdir(parents=True, exist_ok=True)

    plusinject_config = {
        "module": "PLUSINJECT_SIMULATION",
        "next_action": "PROCESS_HOLLOWING_TEST",
        "target_process": "notepad.exe",
        "next_procedure": "TOUGHPROGRESS_CLIENT",
        "safe_mode": True
    }

    toughprogress_config = {
        "module": "TOUGHPROGRESS_CLIENT",
        "calendar_api_url": "",
        "allowed_commands": [
            "GET_HOST_INFO",
            "GET_CURRENT_USER",
            "GET_CURRENT_TIME"
        ],
        "safe_mode": True
    }

    files = []

    for filename, data in [
        ("plusinject_sim.json", plusinject_config),
        ("toughprogress_config.json", toughprogress_config)
    ]:
        path = STAGE2_DIR / filename
        file_hash = save_json(path, data)

        files.append({
            "name": filename,
            "sha256": file_hash
        })

    manifest = {
        "files": files,
        "safe_mode": True
    }

    save_json(STAGE2_DIR / "payload_manifest.json", manifest)

    print("Stage2 설정 파일 생성 완료")
    print("저장 경로:", STAGE2_DIR)
    print("생성 파일 수: 3")


if __name__ == "__main__":
    main()
