"""README のデザイン案の見本（docs/images/sample/*.png）を、紹介ページ用の WebP にして site/assets/samples/ に置く。

使い方：python scripts/site_samples.py   （Pillow が要る）
見本の PNG は scripts/render_sample.mjs で撮り直してから、これを実行する。
- かんばんの画面：原寸（1600 幅）と、スマホ向けの 960 幅
- ロゴ：地の色の余白を詰める
- アイコン：正方形に切る（角の丸めはページの CSS で行う）
"""

from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "images" / "sample"
OUT = ROOT / "site" / "assets" / "samples"
DESIGNS = "abc"
THEMES = ("light", "dark")


def save(img: Image.Image, name: str) -> None:
    dst = OUT / f"{name}.webp"
    img.save(dst, "WEBP", quality=82, method=6)
    print(f"{dst.relative_to(ROOT)} {img.width}x{img.height} {dst.stat().st_size // 1024} KB")


def trim(img: Image.Image) -> Image.Image:
    """四隅の地の色と違う部分だけを残し、高さの 18% の余白を付ける。"""
    color = img.getpixel((img.width // 2, 8))
    bg = Image.new("RGB", img.size, color)
    mask = ImageChops.difference(img, bg).convert("L").point(lambda v: 255 if v > 24 else 0)
    e = 10  # 切り出しの縁に出る 1〜2 px の線は数えない
    x0, y0, x1, y1 = mask.crop((e, e, img.width - e, img.height - e)).getbbox()
    box = (x0 + e, y0 + e, x1 + e, y1 + e)
    pad = round((box[3] - box[1]) * 0.18)
    x0, y0, x1, y1 = box
    w, h = x1 - x0 + pad * 2, y1 - y0 + pad * 2
    out = Image.new("RGB", (w, h), color)
    out.paste(img.crop(box), (pad, pad))
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for d in DESIGNS:
        for t in THEMES:
            img = Image.open(SRC / f"kanban-{d}-{t}.png").convert("RGB")
            save(img, f"kanban-{d}-{t}")
            save(img.resize((960, round(img.height * 960 / img.width)), Image.LANCZOS), f"kanban-{d}-{t}-960")
            save(trim(Image.open(SRC / f"logo-{d}-{t}.png").convert("RGB")), f"logo-{d}-{t}")
        icon = Image.open(SRC / f"icon-{d}.png").convert("RGB")
        side = min(icon.size)
        save(icon.crop((0, 0, side, side)), f"icon-{d}")


if __name__ == "__main__":
    main()
