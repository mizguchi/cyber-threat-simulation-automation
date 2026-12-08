import hashlib
import json
import os
from pathlib import Path

BASE = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"
RESTORED = BASE / "restored_from_zip"

RESULT = BASE / "zip_restore_result.json"
MARKER = BASE / "payload_restored.json"

EXPECTED = {
    "plusinject_sim.json",
    "toughprogress_config.json"
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    errors = []

    # Remove any success marker from an earlier run.
    if MARKER.exists():
        MARKER.unlink()

    try:
        result = json.loads(RESULT.read_text(encoding="utf-8"))

        if result.get("status") != "restored":
            raise ValueError("ZIP restore was not successful")

        if result.get("module") != "ZIP_STAGE2_RESTORE_SIMULATION":
            raise ValueError("Unexpected restore module")

        if result.get("safe_mode") is not True:
            raise ValueError("Restore safe_mode is not true")

        if result.get("checked_hashes") != 2:
            raise ValueError("Restore hash count mismatch")

        if result.get("errors") != []:
            raise ValueError("Restore result contains errors")

        manifest = json.loads(
            (RESTORED / "payload_manifest.json").read_text(
                encoding="utf-8"
            )
        )

        if manifest.get("safe_mode") is not True:
            raise ValueError("Manifest safe_mode is not true")

        entries = manifest.get("files")

        if not isinstance(entries, list):
            raise ValueError("Invalid manifest")

        if {entry["name"] for entry in entries} != EXPECTED:
            raise ValueError("Manifest file list mismatch")

        for entry in entries:
            name = entry["name"]
            data = (RESTORED / name).read_bytes()

            if sha256(data) != entry["sha256"]:
                raise ValueError(f"SHA-256 mismatch: {name}")

            config = json.loads(data.decode("utf-8"))

            if not isinstance(config, dict):
                raise ValueError(f"Invalid JSON: {name}")

            if config.get("safe_mode") is not True:
                raise ValueError(f"safe_mode is not true: {name}")

    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(str(exc))

    if errors:
        print("최종 검증 실패")
        for error in errors:
            print("-", error)
        return

    marker = {
        "status": "restored",
        "module": "ZIP_STAGE2_RESTORE_SIMULATION",
        "next_module": "PLUSINJECT_SIMULATION",
        "safe_mode": True
    }

    MARKER.write_text(
        json.dumps(marker, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    print("최종 복원 마커 생성 완료")
    print("마커 파일:", MARKER)


if __name__ == "__main__":
    main()
