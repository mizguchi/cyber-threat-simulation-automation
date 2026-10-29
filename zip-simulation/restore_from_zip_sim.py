import hashlib
import json
import os
import zipfile
from pathlib import Path

ZIP_PATH = Path("tests") / "integrated_test_package.zip"

BASE_DIR = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"
RESTORE_DIR = BASE_DIR / "restored_from_zip"
RESULT_PATH = BASE_DIR / "zip_restore_result.json"

FILES = {
    "plusinject_sim.json",
    "toughprogress_config.json"
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    errors = []
    checked_hashes = 0

    try:
        # Only restore a package that passed the ZIP validator.
        # Re-run validation for the current ZIP before using this script.
        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            manifest = json.loads(
                zf.read("stage2/payload_manifest.json").decode("utf-8")
            )

            if manifest.get("safe_mode") is not True:
                raise ValueError("Manifest safe_mode is not true")

            entries = manifest.get("files", [])

            if not isinstance(entries, list):
                raise ValueError("Invalid manifest files")

            if {entry["name"] for entry in entries} != FILES:
                raise ValueError("Unexpected Stage2 file list")

            restored = {}

            for entry in entries:
                name = entry["name"]
                data = zf.read("stage2/" + name)

                if sha256(data) != entry["sha256"]:
                    raise ValueError(f"SHA-256 mismatch: {name}")

                config = json.loads(data.decode("utf-8"))

                if not isinstance(config, dict):
                    raise ValueError(f"Invalid JSON object: {name}")

                if config.get("safe_mode") is not True:
                    raise ValueError(f"safe_mode is not true: {name}")

                restored[name] = data
                checked_hashes += 1

            # Write files only after all validation succeeds.
            RESTORE_DIR.mkdir(parents=True, exist_ok=True)

            for name, data in restored.items():
                (RESTORE_DIR / name).write_bytes(data)

            (RESTORE_DIR / "payload_manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8"
            )

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        zipfile.BadZipFile,
        json.JSONDecodeError,
        UnicodeDecodeError,
    ) as exc:
        errors.append(str(exc))

    status = "restored" if not errors else "failed"

    result = {
        "status": status,
        "module": "ZIP_STAGE2_RESTORE_SIMULATION",
        "safe_mode": True,
        "checked_hashes": checked_hashes,
        "errors": errors
    }

    BASE_DIR.mkdir(parents=True, exist_ok=True)

    RESULT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    print("ZIP 기반 복원 결과:", status)
    print("SHA-256 검증 파일 수:", checked_hashes)
    print("결과 파일:", RESULT_PATH)

    for error in errors:
        print("- 오류:", error)


if __name__ == "__main__":
    main()
