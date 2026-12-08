import hashlib
import json
import zipfile
from pathlib import Path

OUTPUT_DIR = Path("tests")
ZIP_PATH = OUTPUT_DIR / "test_package.zip"

FILES = {
    "image/6.json": {
        "module": "TEST_DATA",
        "safe_mode": True
    },
    "image/7.json": {
        "module": "VALIDATION_FIXTURE",
        "safe_mode": True
    }
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def make_minimal_pdf():
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] >> endobj\n"
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]

    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_offset = len(pdf)
    pdf.extend(b"xref\n0 4\n0000000000 65535 f \n")

    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())

    pdf.extend(
        f"trailer << /Size 4 /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode()
    )
    return bytes(pdf)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    contents = {"decoy.pdf": make_minimal_pdf()}

    for name, data in FILES.items():
        contents[name] = (
            json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        ).encode("utf-8")

    # Add five verified JPEG test images
    for i in range(1, 6):
        image_path = Path("tests") / "sample_images" / f"{i}.jpg"

        if not image_path.is_file():
            raise FileNotFoundError(
                f"테스트 이미지가 없습니다: {image_path}"
            )

        contents[f"image/{i}.jpg"] = image_path.read_bytes()

    manifest = {
        "safe_mode": True,
        "files": [
            {"name": name, "sha256": sha256(data)}
            for name, data in sorted(contents.items())
        ]
    }

    contents["package_manifest.json"] = (
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")

    with zipfile.ZipFile(
        ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED
    ) as zf:
        for name, data in contents.items():
            zf.writestr(name, data)

    print(f"ZIP 생성 완료: {ZIP_PATH.resolve()}")
    print(f"포함 파일 수: {len(contents)}")


if __name__ == "__main__":
    main()