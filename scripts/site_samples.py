"""README のデザイン案の見本（docs/images/sample/*.png）を、紹介ページ用の WebP にして site/assets/samples/ に置く。

使い方：python scripts/site_samples.py   （Pillow が要る）
見本の PNG は scripts/render_sample.mjs で撮り直してから、これを実行する。
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "images" / "sample"
OUT = ROOT / "site" / "assets" / "samples"

NAMES = [f"kanban-{d}-{t}" for d in "abc" for t in ("light", "dark")] + ["logos"]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        img = Image.open(SRC / f"{name}.png").convert("RGB")
        dst = OUT / f"{name}.webp"
        img.save(dst, "WEBP", quality=82, method=6)
        print(f"{dst.relative_to(ROOT)} {img.width}x{img.height} {dst.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
