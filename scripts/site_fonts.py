import io
import json
import re
import sys
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "fonts"
OUT = ROOT / "site" / "fonts"
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
SOURCES = {
    "mplus1.woff2": ("mplus1/MPLUS1%5Bwght%5D.ttf", {"wght": (500, 900)}),
    "geist.woff2": ("geist/Geist%5Bwght%5D.ttf", None),
    "geist-mono.woff2": ("geistmono/GeistMono%5Bwght%5D.ttf", None),
}
LATIN = "".join(chr(c) for c in range(0x20, 0x7F)) + "’“”–—…·→"


def strings(lang):
    text = (ROOT / "site" / "assets" / "i18n.js").read_text(encoding="utf-8")
    block = re.search(rf"\n  {lang}: \{{(.*?)\n  \}},", text, re.S).group(1)
    return [re.sub(r"<[^>]+>", "", m) for m in re.findall(r':\s*"((?:[^"\\]|\\.)*)"', block)]


def er_strings(lang):
    out = []

    def walk(v):
        if isinstance(v, dict):
            if lang in v and isinstance(v[lang], str):
                out.append(v[lang])
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)

    walk(json.loads((ROOT / "site" / "assets" / "er.json").read_text(encoding="utf-8")))
    return out


def wanted(name):
    if name.startswith("mplus"):
        return set("".join(strings("ja") + er_strings("ja"))) | set(LATIN) | set("0123456789/（）→←")
    return set(LATIN)


def source(rel):
    path = CACHE / rel.replace("/", "_").replace("%5B", "[").replace("%5D", "]")
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(BASE + rel) as r:
            path.write_bytes(r.read())
    return path


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (rel, axes) in SOURCES.items():
        font = TTFont(source(rel))
        if axes:
            font = instancer.instantiateVariableFont(font, axes)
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
        need = wanted(name) if name.startswith("mplus") else set(LATIN[:95])
        lost = sorted(c for c in need if not c.isspace() and not 0x2000 <= ord(c) <= 0x2BFF and ord(c) not in cmap)
        if lost:
            missing[name] = "".join(lost)
    if missing:
        print(f"NG: glyphs missing from site fonts (run scripts/site_fonts.py): {missing}")
        sys.exit(1)
    print("OK: site fonts cover the text")


if __name__ == "__main__":
    check() if "--check" in sys.argv else build()
