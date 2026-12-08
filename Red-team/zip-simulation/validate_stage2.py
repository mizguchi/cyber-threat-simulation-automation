import hashlib
import json
import os
from pathlib import Path

BASE_DIR = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"
STAGE2_DIR = BASE_DIR / "stage2"
RESULT_PATH = BASE_DIR / "stage2_validation_result.json"

EXPECTED_FILES = {
    "plusinject_sim.json",
    "toughprogress_config.json"
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    errors = []
    checked_hashes = 0

    try:
        manifest_path = STAGE2_DIR / "payload_manifest.json"

        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        if manifest.get("safe_mode") is not True:
            errors.append("Manifest safe_mode is not true")

        entries = manifest.get("files", [])

        if not isinstance(entries, list):
            raise ValueError("Manifest files must be a list")

        found_names = set()

        for entry in entries:
            if not isinstance(entry, dict):
                errors.append("Invalid manifest entry")
                continue

            name = entry.get("name")
            expected_hash = entry.get("sha256")

            if name not in EXPECTED_FILES:
                errors.append(f"Unexpected file: {name}")
                continue

            if name in found_names:
                errors.append(f"Duplicate file: {name}")
                continue

            found_names.add(name)

            path = STAGE2_DIR / name

            if not path.is_file():
                errors.append(f"Missing file: {name}")
                continue

            actual_hash = sha256(path.read_bytes())

            if actual_hash != expected_hash:
                errors.append(f"SHA-256 mismatch: {name}")
                continue

            checked_hashes += 1

            config = json.loads(path.read_text(encoding="utf-8"))

            if not isinstance(config, dict):
                errors.append(f"Invalid JSON object: {name}")
            elif config.get("safe_mode") is not True:
                errors.append(f"safe_mode is not true: {name}")

        missing = EXPECTED_FILES - found_names

        if missing:
            errors.append(f"Missing manifest entries: {sorted(missing)}")

    except (OSError, ValueError, TypeError, KeyError) as exc:
        errors.append(str(exc))

    status = "validated" if not errors else "failed"

    result = {
        "status": status,
        "module": "STAGE2_VALIDATION_SIMULATION",
        "safe_mode": True,
        "checked_hashes": checked_hashes,
        "errors": errors
    }

    BASE_DIR.mkdir(parents=True, exist_ok=True)

    RESULT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("Stage2 검증 결과:", status)
    print("SHA-256 검증 파일 수:", checked_hashes)
    print("결과 파일:", RESULT_PATH)

    for error in errors:
        print("- 오류:", error)


if __name__ == "__main__":
    main()
