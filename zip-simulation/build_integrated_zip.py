import hashlib
import json
import os
import zipfile
from pathlib import Path

BASE_DIR = Path(os.environ.get("TEMP", ".")) / "toughprogress_bas"
STAGE2_DIR = BASE_DIR / "stage2"

SOURCE_ZIP = Path("tests") / "test_package.zip"
OUTPUT_ZIP = Path("tests") / "integrated_test_package.zip"

STAGE2_FILES = [
    "plusinject_sim.json",
    "toughprogress_config.json",
    "payload_manifest.json"
]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if not SOURCE_ZIP.is_file():
        print("오류: 기존 ZIP 파일이 없습니다.")
        return

    contents = {}

    with zipfile.ZipFile(SOURCE_ZIP, "r") as zf:
        for name in zf.namelist():
            if name != "package_manifest.json":
                contents[name] = zf.read(name)

    for filename in STAGE2_FILES:
        path = STAGE2_DIR / filename

        if not path.is_file():
            print("오류: Stage2 파일이 없습니다:", filename)
            return

        contents[f"stage2/{filename}"] = path.read_bytes()

    manifest = {
        "safe_mode": True,
        "files": [
            {"name": name, "sha256": sha256(data)}
            for name, data in sorted(contents.items())
        ]
    }

    contents["package_manifest.json"] = (
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")

    OUTPUT_ZIP.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(
        OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED
    ) as zf:
        for name, data in sorted(contents.items()):
            zf.writestr(name, data)

    print("통합 ZIP 생성 완료")
    print("저장 경로:", OUTPUT_ZIP.resolve())
    print("포함 파일 수:", len(contents))


if __name__ == "__main__":
    main()
