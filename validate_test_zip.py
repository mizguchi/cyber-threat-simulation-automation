
import hashlib
import json
import os
import zipfile
from pathlib import PurePosixPath

ZIP_PATH = os.path.join("tests", "test_package.zip")
RESULT_DIR = os.path.join(
    os.environ.get("TEMP", "."),
    "toughprogress_bas"
)
RESULT_PATH = os.path.join(RESULT_DIR, "zip_validation_result.json")

REQUIRED_FILES = {
    "decoy.pdf",
    "image/1.jpg",
    "image/2.jpg",
    "image/3.jpg",
    "image/4.jpg",
    "image/5.jpg",
    "image/6.json",
    "image/7.json",
    "package_manifest.json",
}

MAX_FILES = 100
MAX_TOTAL_SIZE = 10 * 1024 * 1024


def main():
    errors = []
    checked_files = 0

    try:
        if not os.path.isfile(ZIP_PATH):
            raise FileNotFoundError(f"ZIP not found: {ZIP_PATH}")

        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            entries = zf.infolist()
            names = [entry.filename for entry in entries]

            if len(entries) > MAX_FILES:
                errors.append("File count exceeds limit")

            if len(names) != len(set(names)):
                errors.append("Duplicate file names detected")

            if sum(e.file_size for e in entries) > MAX_TOTAL_SIZE:
                errors.append("Uncompressed size exceeds limit")

            for entry in entries:
                path = PurePosixPath(entry.filename)

                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or "\\" in entry.filename
                    or entry.filename.startswith("/")
                ):
                    errors.append(f"Unsafe path: {entry.filename}")

                mode = (entry.external_attr >> 16) & 0o170000
                if mode == 0o120000:
                    errors.append(f"Symbolic link rejected: {entry.filename}")

                if entry.flag_bits & 0x1:
                    errors.append(f"Encrypted entry rejected: {entry.filename}")

            if not REQUIRED_FILES.issubset(set(names)):
                missing = sorted(REQUIRED_FILES - set(names))
                errors.append(f"Missing required files: {missing}")

            if errors:
                raise ValueError("; ".join(errors))

            # Read files inside the ZIP without extracting or executing them.
            contents = {
                name: zf.read(name)
                for name in names
                if not name.endswith("/")
            }

            if not contents["decoy.pdf"].startswith(b"%PDF-"):
                errors.append("PDF header check failed")

            manifest = json.loads(
                contents["package_manifest.json"].decode("utf-8")
            )

            if manifest.get("safe_mode") is not True:
                errors.append("Manifest safe_mode is not true")

            expected_files = manifest.get("files", [])
            expected_names = REQUIRED_FILES - {"package_manifest.json"}

            if not isinstance(expected_files, list):
                errors.append("Manifest files field is invalid")
                expected_files = []

            expected_hashes = {}

            for item in expected_files:
                if not isinstance(item, dict):
                    errors.append("Invalid manifest entry")
                    continue

                name = item.get("name")
                sha256 = item.get("sha256")

                if not isinstance(name, str) or not isinstance(sha256, str):
                    errors.append("Invalid manifest name or SHA-256")
                    continue

                if name in expected_hashes:
                    errors.append(f"Duplicate manifest entry: {name}")
                    continue

                expected_hashes[name] = sha256

            if set(expected_hashes) != expected_names:
                errors.append("Manifest file list does not match expected files")

            for name in expected_names:
                if name not in contents or name not in expected_hashes:
                    continue

                actual_hash = hashlib.sha256(contents[name]).hexdigest()

                if actual_hash != expected_hashes[name]:
                    errors.append(f"SHA-256 mismatch: {name}")
                else:
                    checked_files += 1

            for name in ("image/6.json", "image/7.json"):
                config = json.loads(contents[name].decode("utf-8"))
                if config.get("safe_mode") is not True:
                    errors.append(f"{name}: safe_mode is not true")

    except (
        OSError,
        ValueError,
        KeyError,
        zipfile.BadZipFile,
        json.JSONDecodeError,
        UnicodeDecodeError,
    ) as exc:
        errors.append(str(exc))

    status = "validated" if not errors else "failed"

    result = {
        "status": status,
        "module": "ZIP_VALIDATOR_SIMULATION",
        "safe_mode": True,
        "checked_hashes": checked_files,
        "errors": errors,
    }

    os.makedirs(RESULT_DIR, exist_ok=True)

    with open(RESULT_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print("검증 결과:", status)
    print("해시 검사 파일 수:", checked_files)
    print("결과 파일:", RESULT_PATH)

    for error in errors:
        print("- 오류:", error)


if __name__ == "__main__":
    main()
