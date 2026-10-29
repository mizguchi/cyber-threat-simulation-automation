import base64
import hashlib
import json
import os
from pathlib import Path

BASE_DIR = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"
STAGE2_DIR = BASE_DIR / "stage2"
RESTORED_DIR = BASE_DIR / "restored_test"
RESULT_PATH = BASE_DIR / "restore_simulation_result.json"

FILES = [
    "plusinject_sim.json",
    "toughprogress_config.json",
    "payload_manifest.json"
]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    errors = []
    checked_hashes = 0

    try:
        RESTORED_DIR.mkdir(parents=True, exist_ok=True)

        # Encode safe JSON data into a simulated package.
        encoded_package = {}

        for filename in FILES:
            source = STAGE2_DIR / filename
            data = source.read_bytes()
            encoded_package[filename] = base64.b64encode(data).decode("ascii")

        # Restore files without executing any content.
        for filename, encoded in encoded_package.items():
            restored_data = base64.b64decode(encoded, validate=True)
            (RESTORED_DIR / filename).write_bytes(restored_data)

        # Validate restored manifest and files.
        manifest = json.loads(
            (RESTORED_DIR / "payload_manifest.json").read_text(
                encoding="utf-8"
            )
        )

        if manifest.get("safe_mode") is not True:
            errors.append("Manifest safe_mode is not true")

        expected_names = set(FILES) - {"payload_manifest.json"}
        found_names = set()

        for entry in manifest.get("files", []):
            name = entry["name"]

            if name not in expected_names or name in found_names:
                errors.append(f"Invalid manifest entry: {name}")
                continue

            found_names.add(name)

            data = (RESTORED_DIR / name).read_bytes()

            if sha256(data) != entry["sha256"]:
                errors.append(f"SHA-256 mismatch: {name}")
                continue

            checked_hashes += 1

            config = json.loads(data.decode("utf-8"))

            if not isinstance(config, dict) or config.get("safe_mode") is not True:
                errors.append(f"Invalid safe_mode: {name}")

        if found_names != expected_names:
            errors.append("Manifest file list mismatch")

    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(str(exc))

    status = "restored" if not errors else "failed"

    result = {
        "status": status,
        "module": "STAGE2_RESTORE_SIMULATION",
        "safe_mode": True,
        "checked_hashes": checked_hashes,
        "errors": errors
    }

    BASE_DIR.mkdir(parents=True, exist_ok=True)

    RESULT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("복원 시뮬레이션 결과:", status)
    print("SHA-256 검증 파일 수:", checked_hashes)
    print("결과 파일:", RESULT_PATH)

    for error in errors:
        print("- 오류:", error)


if __name__ == "__main__":
    main()
