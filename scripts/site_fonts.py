import io
import re
import sys
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "fonts"
OUT = ROOT / "site" / "fonts"
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
SOURCES = {
    "mincho-800.woff2": "shipporiminchob1/ShipporiMinchoB1-ExtraBold.ttf",
    "instrument.woff2": "instrumentserif/InstrumentSerif-Regular.ttf",
    "instrument-italic.woff2": "instrumentserif/InstrumentSerif-Italic.ttf",
}
LATIN = "".join(chr(c) for c in range(0x20, 0x7F)) + "’“”–—…·→"


def strings(lang):
    text = (ROOT / "site" / "assets" / "i18n.js").read_text(encoding="utf-8")
    block = re.search(rf"\n  {lang}: \{{(.*?)\n  \}},", text, re.S).group(1)
    return [re.sub(r"<[^>]+>", "", m) for m in re.findall(r':\s*"((?:[^"\\]|\\.)*)"', block)]


def wanted(name):
    if name.startswith("mincho"):
        return set("".join(strings("ja"))) | set(LATIN) | set("0123456789/")
    return set(LATIN)


def source(rel):
    path = CACHE / rel.replace("/", "_")
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(BASE + rel) as r:
            path.write_bytes(r.read())
    return path


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rel in SOURCES.items():
        font = TTFont(source(rel))
        chars = {c for c in wanted(name) if not c.isspace()} | {" "}
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga", "palt"]
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars)))
        sub.subset(font)
        font.flavor = "woff2"
        font.save(OUT / name)
        print(name, (OUT / name).stat().st_size)


def check():
    missing = {}
    for name in SOURCES:
        cmap = TTFont(OUT / name).getBestCmap()
        need = wanted(name) if name.startswith("mincho") else set(LATIN[:95])
        lost = sorted(c for c in need if not c.isspace() and ord(c) not in cmap)
        if lost:
            missing[name] = "".join(lost)
    if missing:
        print(f"NG: glyphs missing from site fonts (run scripts/site_fonts.py): {missing}")
        sys.exit(1)
    print("OK: site fonts cover the text")


if __name__ == "__main__":
    check() if "--check" in sys.argv else build()
