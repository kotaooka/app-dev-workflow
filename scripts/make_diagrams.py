import base64
import io
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape, unescape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
FONT_DIR = ROOT / ".cache" / "fonts"
FONT_BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {
    ("ZK", 500): "zenkakugothicnew/ZenKakuGothicNew-Medium.ttf",
    ("ZK", 700): "zenkakugothicnew/ZenKakuGothicNew-Bold.ttf",
    ("ZK", 900): "zenkakugothicnew/ZenKakuGothicNew-Black.ttf",
    ("JBM", 700): "jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
}
WEIGHT_MAP = {"ZK": {400: 500, 500: 500, 700: 700, 800: 900, 900: 900}, "JBM": {400: 700, 500: 700, 700: 700, 800: 700}}

THEMES = {
    "dark": {
        "bg": "#0d1720",
        "panel": "#13212d",
        "card": "#182a38",
        "line": "#2a4152",
        "ink": "#e8eef3",
        "sub": "#93a7b6",
        "num": "#5f7a8c",
        "accent": "#f0a531",
        "accent_ink": "#1a1206",
        "pass": "#5fd38d",
        "stop": "#ff6b6b",
        "belt": "#223646",
        "belt_mark": "#335064",
        "glow": "#f0a53133",
    },
    "light": {
        "bg": "#eef3f6",
        "panel": "#ffffff",
        "card": "#ffffff",
        "line": "#c9d6df",
        "ink": "#12202b",
        "sub": "#52687a",
        "num": "#8aa0b0",
        "accent": "#c97a00",
        "accent_ink": "#ffffff",
        "pass": "#1f8a4c",
        "stop": "#c93636",
        "belt": "#d6e1e8",
        "belt_mark": "#b7c8d3",
        "glow": "#c97a0022",
    },
}

SANS = "ZK,'Hiragino Sans','Yu Gothic UI',sans-serif"
MONO = "JBM,'Consolas',monospace"


def font_file(key):
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    path = FONT_DIR / Path(FONTS[key]).name.replace("%5B", "[").replace("%5D", "]")
    if not path.exists():
        with urllib.request.urlopen(FONT_BASE + FONTS[key]) as r:
            path.write_bytes(r.read())
    return path


def embedded_fonts(body):
    used = {}
    for fam, weight, content in re.findall(r'<text [^>]*font-family="([^",]+)[^"]*" font-size="[^"]*" font-weight="(\d+)"[^>]*>(.*?)</text>', body):
        key = (fam, WEIGHT_MAP[fam][int(weight)])
        used.setdefault(key, set()).update(unescape(content))
    rules = []
    for (fam, weight), chars in sorted(used.items()):
        font = TTFont(font_file((fam, weight)))
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["*"]
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars)) + " ")
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        data = base64.b64encode(buf.getvalue()).decode("ascii")
        css_weight = "100 900" if fam == "JBM" else str(weight)
        rules.append(f"@font-face{{font-family:{fam};font-weight:{css_weight};src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "<style>" + "".join(rules) + "</style>"


def text(x, y, s, size, fill, weight=400, anchor="start", family=SANS, extra=""):
    zk = family.startswith("ZK")
    w = WEIGHT_MAP["ZK" if zk else "JBM"][weight]
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{w if zk else weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{escape(s)}</text>'


def svg(w, h, t, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
        f'{embedded_fonts(body)}<rect width="{w}" height="{h}" rx="18" fill="{t["bg"]}"/>{body}</svg>'
    )


def person(cx, cy, color):
    return (
        f'<circle cx="{cx}" cy="{cy - 6}" r="5" fill="{color}"/>'
        f'<path d="M{cx - 9},{cy + 9} a9,8 0 0 1 18,0 z" fill="{color}"/>'
    )


def check(cx, cy, color, r=11):
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="2.2"/>'
        f'<path d="M{cx - 5},{cy} l3.5,3.8 l6.5,-7.5" fill="none" stroke="{color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def flow(t):
    w, h = 960, 600
    b = []
    b.append(text(40, 58, "工程の流れ", 24, t["ink"], 700))
    b.append(text(40, 86, "利用者がするのは、答える・選ぶ・承認する・OK を出す、の 4 つだけ", 14, t["sub"]))
    b.append(person(718, 52, t["accent"]))
    b.append(text(736, 57, "利用者の出番", 13, t["sub"]))
    b.append(f'<rect x="830" y="44" width="18" height="18" rx="4" fill="{t["card"]}" stroke="{t["line"]}"/>')
    b.append(text(854, 57, "Claude", 13, t["sub"]))

    rows = [
        [("01", "インタビュー", "目的・場面・基準"), ("02", "技術の選定", "2〜3 案を比較"), ("03", "デザイン案 × 3", "配色・書体・アイコン"), ("04", "仕様書", "完了の条件と確かめ方")],
        [("05", "実装計画", "作業ごとのテスト"), ("06", "テストを先に書く", "期待値は別の出典"), ("07", "自動検査", "画面・漏れ・脆弱性"), ("08", "コードレビュー", "経緯を知らない目")],
        [("09", "自動リリース", "署名つき・鍵を照合"), ("10", "報告", "結果と残る問題")],
    ]
    gates = ["承認", "OK", None]
    cw, ch, gap = 156, 84, 18
    x0 = 40
    ys = [128, 278, 428]
    for r, (row, y) in enumerate(zip(rows, ys)):
        belt_y = y + ch / 2
        end_x = x0 + len(row) * (cw + gap) + (110 if gates[r] else 0)
        b.append(f'<rect x="{x0 - 10}" y="{belt_y - 5}" width="{end_x - x0 + 10}" height="10" rx="5" fill="{t["belt"]}"/>')
        for k in range(int((end_x - x0) / 22)):
            bx = x0 + k * 22
            b.append(f'<rect x="{bx}" y="{belt_y - 1}" width="10" height="2" fill="{t["belt_mark"]}"/>')
        for i, (n, title, sub) in enumerate(row):
            x = x0 + i * (cw + gap)
            b.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" fill="{t["card"]}" stroke="{t["line"]}" stroke-width="1.2"/>')
            b.append(text(x + 14, y + 26, n, 13, t["num"], 700, family=MONO))
            b.append(text(x + 14, y + 52, title, 16, t["ink"], 700))
            b.append(text(x + 14, y + 72, sub, 12, t["sub"]))
        gx = x0 + len(row) * (cw + gap)
        if gates[r]:
            gy = y - 6
            b.append(f'<rect x="{gx - 4}" y="{gy - 4}" width="108" height="{ch + 20}" rx="16" fill="{t["glow"]}"/>')
            b.append(f'<rect x="{gx}" y="{gy}" width="100" height="{ch + 12}" rx="14" fill="{t["accent"]}"/>')
            b.append(person(gx + 50, gy + 30, t["accent_ink"]))
            b.append(text(gx + 50, gy + 70, gates[r], 17, t["accent_ink"], 800, "middle"))
            b.append(text(gx + 50, gy + 88, "利用者", 11, t["accent_ink"], 400, "middle"))
            if r < 2:
                nx = gx + 50
                ny = ys[r + 1] - 6
                b.append(f'<path d="M{nx},{gy + ch + 12} C{nx},{ny - 20} {x0 + cw / 2},{gy + ch + 40} {x0 + cw / 2},{ys[r + 1]}" fill="none" stroke="{t["line"]}" stroke-width="2" stroke-dasharray="5 5"/>')
                b.append(f'<path d="M{x0 + cw / 2 - 6},{ys[r + 1] - 9} l6,8 l6,-8" fill="none" stroke="{t["line"]}" stroke-width="2"/>')
        else:
            last_x = x0 + (len(row) - 1) * (cw + gap) + cw
            b.append(check(last_x + 40, belt_y, t["pass"], 16))
            b.append(text(last_x + 66, belt_y - 4, "Release", 15, t["ink"], 700))
            b.append(text(last_x + 66, belt_y + 16, "GitHub Actions が作る", 12, t["sub"]))
    b.append(f'<path d="M{x0},{555} h{w - 80}" stroke="{t["line"]}" stroke-width="1"/>')
    b.append(text(x0, 582, "小さな変更（誤字・設定値）は 01〜05 と 08 を省いた軽い手順に自動で切り替わる", 13, t["sub"]))
    return svg(w, h, t, "".join(b))


def gates(t):
    w, h = 960, 420
    b = []
    b.append(text(40, 58, "品質の関門", 24, t["ink"], 700))
    b.append(text(40, 86, "先へ進む前に、関門ごとに止める", 14, t["sub"]))
    items = [
        ("仕様の承認", "聞き違い・のまま作る"),
        ("テスト先行", "コードと同じ・計算の期待値"),
        ("画面の検査", "はみ出し・小さな押し所・低コントラスト"),
        ("漏れの検査", "API キー・個人情報・端末の番号"),
        ("脆弱性", "既知の穴が・ある依存"),
        ("レビュー", "思い込みの・見落とし"),
        ("署名の照合", "別の鍵で・署名された・配布物"),
    ]
    n = len(items)
    x0, x1 = 100, w - 100
    lane_y = 190
    b.append(f'<rect x="{x0 - 30}" y="{lane_y - 7}" width="{x1 - x0 + 60}" height="14" rx="7" fill="{t["belt"]}"/>')
    step = (x1 - x0) / (n - 1)
    for i, (name, stops) in enumerate(items):
        cx = x0 + i * step
        b.append(f'<rect x="{cx - 4}" y="{lane_y - 62}" width="8" height="54" rx="3" fill="{t["line"]}"/>')
        b.append(f'<rect x="{cx - 22}" y="{lane_y - 78}" width="44" height="20" rx="6" fill="{t["accent"]}"/>')
        b.append(text(cx, lane_y - 63, f"{i + 1:02d}", 12, t["accent_ink"], 800, "middle", MONO))
        b.append(f'<circle cx="{cx}" cy="{lane_y}" r="15" fill="{t["panel"]}" stroke="{t["pass"]}" stroke-width="2.4"/>')
        b.append(f'<path d="M{cx - 6},{lane_y} l4,4.5 l8,-9" fill="none" stroke="{t["pass"]}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>')
        b.append(text(cx, lane_y + 42, name, 15, t["ink"], 700, "middle"))
        b.append(f'<path d="M{cx - 5},{lane_y + 60} l10,10 M{cx + 5},{lane_y + 60} l-10,10" stroke="{t["stop"]}" stroke-width="2.4" stroke-linecap="round"/>')
        lines = stops.split("・")
        for j, ln in enumerate(lines):
            b.append(text(cx, lane_y + 92 + j * 17, ln, 12, t["sub"], 400, "middle"))
    b.append(text(x1 + 30, lane_y + 5, "▶", 14, t["pass"], 700, "middle"))
    b.append(f'<path d="M40,{h - 52} h{w - 80}" stroke="{t["line"]}" stroke-width="1"/>')
    b.append(f'<path d="M{44},{h - 30} l8,8 M{52},{h - 30} l-8,8" stroke="{t["stop"]}" stroke-width="2.2" stroke-linecap="round"/>')
    b.append(text(62, h - 21, "＝その関門で止めるもの。不合格は緩めて通さず、そのまま報告する", 13, t["sub"]))
    return svg(w, h, t, "".join(b))


def m365(t):
    w, h = 960, 520
    b = []
    b.append(text(40, 58, "Microsoft 365 Copilot Chat 版のやり取り", 24, t["ink"], 700))
    b.append(text(40, 86, "Copilot は PC のファイルに触れない。PowerShell を介して読み、渡し、確かめる", 14, t["sub"]))
    cols = [(160, "Copilot Chat", "考える・作る"), (480, "利用者", "貼る・実行する"), (800, "PC のフォルダ", "Excel・コード・データ")]
    top, bot = 122, 492
    for cx, name, sub in cols:
        hl = name == "利用者"
        b.append(f'<rect x="{cx - 120}" y="{top}" width="240" height="64" rx="14" fill="{t["accent"] if hl else t["card"]}" stroke="{t["line"]}"/>')
        if hl:
            b.append(person(cx - 78, top + 34, t["accent_ink"]))
        b.append(text(cx + (8 if hl else 0), top + 30, name, 17, t["accent_ink"] if hl else t["ink"], 700, "middle"))
        b.append(text(cx + (8 if hl else 0), top + 50, sub, 12, t["accent_ink"] if hl else t["sub"], 400, "middle"))
        b.append(f'<path d="M{cx},{top + 64} V{bot}" stroke="{t["line"]}" stroke-width="2" stroke-dasharray="3 6"/>')
    steps = [
        (160, 480, "1", "読み取りのコード（相対パス・読むだけ）", False),
        (480, 800, "2", "貼り付けて実行", False),
        (800, 480, "3", "出力（値は伏せる）", True),
        (480, 160, "4", "出力を貼り返す", False),
        (160, 480, "5", "新しいファイル／バックアップつきの書き換え", False),
        (480, 800, "6", "置く・確認用のテストを実行", False),
        (480, 160, "7", "結果を貼り返す → 判定と報告", False),
    ]
    y = 230
    for a, z, n, label, dashed in steps:
        d = 1 if z > a else -1
        sx, ex = a + d * 14, z - d * 14
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        col = t["accent"] if n in ("5",) else t["sub"]
        b.append(f'<path d="M{sx},{y} H{ex}" stroke="{col}" stroke-width="2.2"{dash}/>')
        b.append(f'<path d="M{ex - d * 9},{y - 6} L{ex},{y} L{ex - d * 9},{y + 6}" fill="none" stroke="{col}" stroke-width="2.2" stroke-linejoin="round"/>')
        mx = (a + z) / 2
        nx = a + d * 24
        b.append(f'<circle cx="{nx}" cy="{y}" r="11" fill="{t["bg"]}" stroke="{col}" stroke-width="1.8"/>')
        b.append(text(nx, y + 4.5, n, 12, col, 800, "middle", MONO))
        b.append(f'<rect x="{mx - len(label) * 6.6 - 10}" y="{y - 27}" width="{len(label) * 13.2 + 20}" height="20" rx="6" fill="{t["bg"]}"/>')
        b.append(text(mx, y - 12, label, 13, t["ink"], 500, "middle"))
        y += 38
    return svg(w, h, t, "".join(b))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("flow", flow), ("gates", gates), ("m365", m365)):
        for theme, t in THEMES.items():
            (OUT / f"{name}-{theme}.svg").write_text(fn(t), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
