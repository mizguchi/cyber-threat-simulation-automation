from pathlib import Path
from PIL import Image, ImageDraw

output_dir = Path("tests") / "sample_images"
output_dir.mkdir(parents=True, exist_ok=True)

colors = [
    (220, 235, 250),
    (220, 245, 230),
    (250, 235, 215),
    (240, 225, 250),
    (250, 230, 235),
]

for i, color in enumerate(colors, start=1):
    image = Image.new("RGB", (640, 400), color)

    draw = ImageDraw.Draw(image)
    draw.text((30, 30), f"BAS TEST IMAGE {i}", fill=(30, 30, 30))
    draw.text((30, 65), "SAFE SIMULATION", fill=(60, 60, 60))

    output_path = output_dir / f"{i}.jpg"
    image.save(output_path, format="JPEG", quality=90)

    print(f"[OK] {output_path}")

print("[SUCCESS] JPEG 이미지 5개 생성 완료")