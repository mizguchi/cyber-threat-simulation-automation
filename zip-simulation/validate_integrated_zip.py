import hashlib
import json
import os
import re
import zipfile
from pathlib import Path, PurePosixPath

ZIP_PATH = Path("tests") / "integrated_test_package.zip"

RESULT_DIR = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"
RESULT_PATH = RESULT_DIR / "integrated_zip_validation_result.json"

REQUIRED_FILES = {
    "decoy.pdf",
    "image/1.jpg",
    "image/2.jpg",
    "image/3.jpg",
    "image/4.jpg",
    "image/5.jpg",
    "image/6.json",
    "image/7.json",
    "stage2/plusinject_sim.json",
    "stage2/toughprogress_config.json",
    "stage2/payload_manifest.json",
    "package_manifest.json",
}

STAGE2_FILES = {
    "plusinject_sim.json",
    "toughprogress_config.json",
}

MAX_FILES = 100
MAX_TOTAL_SIZE = 10 * 1024 * 1024


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def check_manifest(manifest, contents, expected_names, prefix=""):
    errors = []
    checked = 0

    if not isinstance(manifest, dict):
        return ["Invalid manifest object"], 0

    if manifest.get("safe_mode") is not True:
        errors.append("Manifest safe_mode is not true")

    entries = manifest.get("files")

    if not isinstance(entries, list):
        return errors + ["Manifest files must be a list"], 0

    found = set()

    for entry in entries:
        if not isinstance(entry, dict):
            errors.append("Invalid manifest entry")
            continue

        name = entry.get("name")
        expected_hash = entry.get("sha256")

        if not isinstance(name, str) or name not in expected_names:
            errors.append(f"Unexpected manifest entry: {name}")
            continue

        if name in found:
            errors.append(f"Duplicate manifest entry: {name}")
            continue

        found.add(name)

        if not isinstance(expected_hash, str) or not re.fullmatch(
            r"[0-9a-fA-F]{64}", expected_hash
        ):
            errors.append(f"Invalid SHA-256 value: {name}")
            continue

        full_name = prefix + name

        if full_name not in contents:
            errors.append(f"Missing file: {full_name}")
            continue

        if sha256(contents[full_name]) != expected_hash.lower():
            errors.append(f"SHA-256 mismatch: {full_name}")
        else:
            checked += 1

    if found != expected_names:
        errors.append("Manifest file list mismatch")

    return errors, checked


def main():
    errors = []
    checked_hashes = 0

    try:
        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            entries = zf.infolist()
            names = [entry.filename for entry in entries]

            if len(entries) > MAX_FILES:
                raise ValueError("ZIP file count exceeds limit")

            if len(names) != len(set(names)):
                raise ValueError("Duplicate ZIP entries detected")

            if set(names) != REQUIRED_FILES:
                raise ValueError("ZIP file list does not match required files")

            if sum(e.file_size for e in entries) > MAX_TOTAL_SIZE:
                raise ValueError("ZIP uncompressed size exceeds limit")

            for entry in entries:
                name = entry.filename
                path = PurePosixPath(name)

                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or "\\" in name
                    or name.startswith("/")
                    or ":" in name
                ):
                    raise ValueError(f"Unsafe ZIP path: {name}")

                mode = (entry.external_attr >> 16) & 0o170000

                if mode == 0o120000:
                    raise ValueError(f"Symbolic link rejected: {name}")

                if entry.flag_bits & 0x1:
                    raise ValueError(f"Encrypted ZIP entry rejected: {name}")

            contents = {
                name: zf.read(name)
                for name in names
            }

        if not contents["decoy.pdf"].startswith(b"%PDF-"):
            errors.append("PDF header check failed")

        package_manifest = json.loads(
            contents["package_manifest.json"].decode("utf-8")
        )

        package_errors, package_checked = check_manifest(
            package_manifest,
            contents,
            REQUIRED_FILES - {"package_manifest.json"}
        )

        errors.extend(package_errors)
        checked_hashes += package_checked

        stage2_manifest = json.loads(
            contents["stage2/payload_manifest.json"].decode("utf-8")
        )

        stage2_errors, stage2_checked = check_manifest(
            stage2_manifest,
            contents,
            STAGE2_FILES,
            prefix="stage2/"
        )

        errors.extend(stage2_errors)
        checked_hashes += stage2_checked

        for name in [
            "image/6.json",
            "image/7.json",
            "stage2/plusinject_sim.json",
            "stage2/toughprogress_config.json",
        ]:
            config = json.loads(contents[name].decode("utf-8"))

            if not isinstance(config, dict):
                errors.append(f"Invalid JSON object: {name}")
            elif config.get("safe_mode") is not True:
                errors.append(f"safe_mode is not true: {name}")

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

    status = "validated" if not errors else "failed"

    result = {
        "status": status,
        "module": "INTEGRATED_ZIP_VALIDATOR_SIMULATION",
        "safe_mode": True,
        "checked_hashes": checked_hashes,
        "errors": errors,
    }

    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    RESULT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    print("통합 ZIP 검증 결과:", status)
    print("SHA-256 검증 파일 수:", checked_hashes)
    print("결과 파일:", RESULT_PATH)

    for error in errors:
        print("- 오류:", error)


if __name__ == "__main__":
    main()
