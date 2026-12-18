"""README の図を作る。色と組みは紹介ページ（site/）にそろえる。

- 地は墨（ダーク）と生成り（ライト）、罫は細い 1 本、角は小さく、影・光・グラデーションは使わない
- ライムは「利用者の出番」だけに使う（紹介ページと同じ意味）
- 書体は紹介ページと同じ M PLUS 1 と Geist Mono を、図で使う文字だけに絞って埋め込む（fontTools と brotli が要る）
- ER 図は site/assets/er.json から作り、紹介ページで使う配置（site/assets/er-layout.json）も書き出す
"""

import base64
import io
import json
import re
import sys
from html import unescape
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_fonts import source

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
WEIGHT = {400: 400, 500: 500, 600: 600, 700: 700, 800: 700, 900: 700}

THEMES = {
    "dark": {
        "bg": "#0d0e0c",
        "card": "#151613",
        "rule": "#2c2d29",
        "ink": "#ecebe4",
        "sub": "#a9a89f",
        "num": "#86857c",
        "accent": "#d4ff3f",
        "accent_text": "#d4ff3f",
        "accent_ink": "#0d0e0c",
        "ok": "#d4ff3f",
        "stop": "#ffb347",
    },
    "light": {
        "bg": "#f2f1eb",
        "card": "#fbfaf6",
        "rule": "#d6d5cf",
        "ink": "#121310",
        "sub": "#45453f",
        "num": "#62625b",
        "accent": "#d4ff3f",
        "accent_text": "#3d5200",
        "accent_ink": "#121310",
        "ok": "#2f6b00",
        "stop": "#9a4a00",
    },
}

SANS = "adw-sans,'Yu Gothic UI','Hiragino Sans','Noto Sans JP',system-ui,sans-serif"
MONO = "adw-mono,Consolas,'SF Mono',Menlo,ui-monospace,monospace"
FONTS = {
    "adw-sans": ("mplus1/MPLUS1%5Bwght%5D.ttf", {"wght": (400, 700)}),
    "adw-mono": ("geistmono/GeistMono%5Bwght%5D.ttf", None),
}
_font_cache = {}


def fontface(body):
    chars = set()
    for m in re.findall(r">([^<>]+)<", body):
        chars |= set(unescape(m))
    chars = "".join(sorted(c for c in chars if not c.isspace())) + " "
    css = []
    for family, (rel, axes) in FONTS.items():
        key = (family, chars)
        if key not in _font_cache:
            font = TTFont(source(rel), recalcTimestamp=False)
            if axes:
                font = instancer.instantiateVariableFont(font, axes)
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.layout_features = ["kern", "palt"]
            sub = subset.Subsetter(opts)
            sub.populate(text=chars)
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff2"
            font.save(buf)
            _font_cache[key] = base64.b64encode(buf.getvalue()).decode()
        lo, hi = axes["wght"] if axes else (100, 900)
        css.append(
            f"@font-face{{font-family:{family};font-weight:{lo} {hi};"
            f"src:url(data:font/woff2;base64,{_font_cache[key]}) format('woff2')}}"
        )
    return "<defs><style>" + "".join(css) + "</style></defs>"


def text(x, y, s, size, fill, weight=400, anchor="start", family=SANS, extra=""):
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{WEIGHT[weight]}" fill="{fill}" text-anchor="{anchor}" {extra}>{escape(s)}</text>'


def svg(w, h, t, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
        f'{fontface(body)}<rect width="{w}" height="{h}" rx="10" fill="{t["bg"]}"/>{body}</svg>'
    )


def rule(x, y, length, t):
    return f'<path d="M{x},{y} h{length}" stroke="{t["rule"]}" stroke-width="1"/>'


def tick(cx, cy, color, s=1.0):
    return (
        f'<path d="M{cx - 6 * s},{cy} l{4 * s},{4.5 * s} l{8 * s},{-9 * s}" fill="none" stroke="{color}" '
        f'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def head(t, title, sub, w):
    return (
        text(40, 60, title, 26, t["ink"], 700)
        + text(40, 90, sub, 14, t["sub"])
    )


def legend(t, x, y):
    return (
        f'<rect x="{x}" y="{y - 11}" width="12" height="12" rx="2" fill="{t["accent"]}"/>'
        + text(x + 20, y, "利用者の出番", 13, t["sub"])
        + f'<rect x="{x + 124}" y="{y - 11}" width="12" height="12" rx="2" fill="{t["card"]}" stroke="{t["rule"]}"/>'
        + text(x + 144, y, "Claude", 13, t["sub"])
    )


def flow(t):
    w, h = 960, 596
    b = [head(t, "工程の流れ", "利用者がするのは、答える・選ぶ・承認する・OK を出す、の 4 つだけ", w), legend(t, 728, 64)]

    rows = [
        [("01", "インタビュー", "目的・場面・基準"), ("02", "技術の選定", "2〜3 案を比較"), ("03", "デザイン案 × 3", "配色・書体・アイコン"), ("04", "仕様書", "完了の条件と確かめ方")],
        [("05", "実装計画", "作業ごとのテスト"), ("06", "テストを先に書く", "期待値は別の出典"), ("07", "自動検査", "画面・漏れ・脆弱性"), ("08", "コードレビュー", "経緯を知らない目")],
        [("09", "自動リリース", "署名つき・鍵を照合"), ("10", "報告", "結果と残る問題")],
    ]
    gates = ["承認", "OK", None]
    cw, ch, gap = 158, 86, 16
    x0 = 40
    ys = [132, 276, 420]
    gw = 112
    for r, (row, y) in enumerate(zip(rows, ys)):
        mid = y + ch / 2
        for i, (n, title, sub) in enumerate(row):
            x = x0 + i * (cw + gap)
            if i:
                b.append(f'<path d="M{x - gap},{mid} h{gap}" stroke="{t["rule"]}" stroke-width="1"/>')
            b.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="6" fill="{t["card"]}" stroke="{t["rule"]}"/>')
            b.append(text(x + 16, y + 26, n, 12, t["num"], 400, family=MONO))
            b.append(text(x + 16, y + 52, title, 16, t["ink"], 700))
            b.append(text(x + 16, y + 72, sub, 12, t["sub"]))
        gx = x0 + len(row) * (cw + gap)
        if gates[r]:
            b.append(f'<path d="M{gx - gap},{mid} h{gap}" stroke="{t["rule"]}" stroke-width="1"/>')
            b.append(f'<rect x="{gx}" y="{y}" width="{gw}" height="{ch}" rx="6" fill="{t["accent"]}"/>')
            b.append(text(gx + 16, y + 26, "利用者", 12, t["accent_ink"], 400))
            b.append(text(gx + 16, y + 60, gates[r], 22, t["accent_ink"], 700))
            if r < 2:
                ny = ys[r + 1]
                cx = x0 + cw / 2
                b.append(
                    f'<path d="M{gx + gw / 2},{y + ch} V{y + ch + 22} H{cx} V{ny}" fill="none" stroke="{t["rule"]}" stroke-width="1"/>'
                )
                b.append(f'<path d="M{cx - 5},{ny - 7} l5,6 l5,-6" fill="none" stroke="{t["num"]}" stroke-width="1.4"/>')
        else:
            b.append(f'<path d="M{gx - gap},{mid} h{gap + 8}" stroke="{t["rule"]}" stroke-width="1"/>')
            b.append(tick(gx + 26, mid, t["ok"], 1.3))
            b.append(text(gx + 48, mid - 4, "Release", 16, t["ink"], 700))
            b.append(text(gx + 48, mid + 16, "GitHub Actions が作る", 12, t["sub"]))
    b.append(rule(x0, 548, w - 80, t))
    b.append(text(x0, 576, "小さな変更（誤字・設定値）は 01〜05 と 08 を省いた軽い手順に切り替わる", 13, t["sub"]))
    return svg(w, h, t, "".join(b))


def gates(t):
    w, h = 960, 404
    b = [head(t, "品質の関門", "先へ進む前に、関門ごとに止める", w)]
    items = [
        ("仕様の承認", "聞き違い・のまま作る", True),
        ("テスト先行", "コードと同じ・計算の期待値", False),
        ("Lint", "未使用の変数・未定義の名前・重複した定義", False),
        ("画面の検査", "はみ出し・小さな押し所・低コントラスト", False),
        ("漏れの検査", "API キー・個人情報・端末の番号", False),
        ("脆弱性", "既知の穴が・ある依存", False),
        ("レビュー", "思い込みの・見落とし", False),
        ("署名の照合", "別の鍵で・署名された・配布物", False),
    ]
    n = len(items)
    x0, x1 = 100, w - 100
    lane = 176
    step = (x1 - x0) / (n - 1)
    b.append(f'<path d="M{x0 - 40},{lane} H{x1 + 40}" stroke="{t["rule"]}" stroke-width="1"/>')
    b.append(f'<path d="M{x1 + 34},{lane - 5} l6,5 l-6,5" fill="none" stroke="{t["num"]}" stroke-width="1.4"/>')
    for i, (name, stops, yours) in enumerate(items):
        cx = x0 + i * step
        b.append(text(cx, lane - 34, f"{i + 1:02d}", 12, t["num"], 400, "middle", MONO))
        if yours:
            b.append(f'<circle cx="{cx}" cy="{lane}" r="14" fill="{t["accent"]}"/>')
            b.append(tick(cx, lane, t["accent_ink"]))
        else:
            b.append(f'<circle cx="{cx}" cy="{lane}" r="14" fill="{t["card"]}" stroke="{t["rule"]}"/>')
            b.append(tick(cx, lane, t["ok"]))
        b.append(text(cx, lane + 44, name, 15, t["accent_text"] if yours else t["ink"], 700, "middle"))
        b.append(rule(cx - 44, lane + 60, 88, t))
        for j, ln in enumerate(stops.split("・")):
            b.append(text(cx, lane + 82 + j * 18, ln, 12, t["sub"], 400, "middle"))
    b.append(rule(40, h - 50, w - 80, t))
    b.append(text(40, h - 22, "罫の下が、その関門で止めるもの。不合格は緩めて通さず、そのまま報告する", 13, t["sub"]))
    return svg(w, h, t, "".join(b))


def m365(t):
    w, h = 960, 520
    b = [head(t, "Microsoft 365 Copilot Chat 版のやり取り", "Copilot は PC のファイルに触れない。PowerShell を介して読み、渡し、確かめる", w)]
    cols = [(160, "Copilot Chat", "考える・作る"), (480, "利用者", "貼る・実行する"), (800, "PC のフォルダ", "Excel・コード・データ")]
    top, bot = 124, 492
    for cx, name, sub in cols:
        you = name == "利用者"
        fill = t["accent"] if you else t["card"]
        stroke = "" if you else f' stroke="{t["rule"]}"'
        ink = t["accent_ink"] if you else t["ink"]
        b.append(f'<rect x="{cx - 120}" y="{top}" width="240" height="64" rx="6" fill="{fill}"{stroke}/>')
        b.append(text(cx, top + 30, name, 17, ink, 700, "middle"))
        b.append(text(cx, top + 50, sub, 12, t["accent_ink"] if you else t["sub"], 400, "middle"))
        b.append(f'<path d="M{cx},{top + 64} V{bot}" stroke="{t["rule"]}" stroke-width="1"/>')
    steps = [
        (160, 480, "1", "読み取りのコード（相対パス・読むだけ）", False),
        (480, 800, "2", "貼り付けて実行", False),
        (800, 480, "3", "出力（値は伏せる）", True),
        (480, 160, "4", "出力を貼り返す", False),
        (160, 480, "5", "新しいファイル／バックアップつきの書き換え", False),
        (480, 800, "6", "置く・確認用のテストを実行", False),
        (480, 160, "7", "結果を貼り返す → 判定と報告", False),
    ]
    y = 232
    for a, z, n, label, dashed in steps:
        d = 1 if z > a else -1
        sx, ex = a + d * 6, z - d * 6
        dash = ' stroke-dasharray="4 4"' if dashed else ""
        b.append(f'<path d="M{sx},{y} H{ex}" stroke="{t["num"]}" stroke-width="1.4"{dash}/>')
        b.append(f'<path d="M{ex - d * 7},{y - 5} L{ex},{y} L{ex - d * 7},{y + 5}" fill="none" stroke="{t["num"]}" stroke-width="1.4" stroke-linejoin="round"/>')
        mx = (a + z) / 2
        b.append(
            f'<text x="{mx}" y="{y - 12}" font-family="{SANS}" font-size="13" fill="{t["ink"]}" text-anchor="middle">'
            f'<tspan font-family="{MONO}" font-size="12" fill="{t["num"]}">{n}</tspan> {escape(label)}</text>'
        )
        y += 38
    return svg(w, h, t, "".join(b))


def hero(t):
    w, h = 960, 360
    b = [
        f'<rect x="40" y="38" width="10" height="10" fill="{t["accent"]}"/>',
        text(62, 48, "app-dev-workflow", 14, t["ink"], 500, family=MONO),
        text(w - 40, 48, "Claude のための Agent Skill", 14, t["sub"], 500, "end"),
        text(36, 160, "作りたい、と", 76, t["ink"], 700, extra='letter-spacing="-1.5"'),
        text(36, 252, "言うだけ。", 76, t["ink"], 700, extra='letter-spacing="-1.5"'),
        rule(40, 290, w - 80, t),
        text(40, 322, "聞き取りから仕様、デザイン、テスト、レビュー、リリースまで。", 15, t["sub"], 500),
        text(40, 344, "Claude がアプリ作りを最後まで進め、確かめた結果を残します。", 15, t["sub"], 500),
    ]
    return svg(w, h, t, "".join(b))


ER_JSON = ROOT / "site" / "assets" / "er.json"
ER_LAYOUT = ROOT / "site" / "assets" / "er-layout.json"
ER = {"w": 1120, "x0": 105, "dx": 224, "rows": [150, 340, 440, 540, 640, 740], "bw": 150, "bh": 56,
      "frame": [24, 196, 1072, 596], "h": 820}


def er_boxes(data):
    out = {}
    for nd in data["nodes"]:
        cx = ER["x0"] + nd["col"] * ER["dx"]
        cy = ER["rows"][nd["row"]]
        out[nd["id"]] = {"x": cx - ER["bw"] / 2, "y": cy - ER["bh"] / 2, "w": ER["bw"], "h": ER["bh"], "cx": cx, "cy": cy,
                         "col": nd["col"], "row": nd["row"]}
    return out


def cubic(p0, p1, p2, p3, s=0.5):
    u = 1 - s
    return tuple(u ** 3 * a + 3 * u * u * s * b + 3 * u * s * s * c + s ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))


def clip(box, toward):
    dx, dy = toward[0] - box["cx"], toward[1] - box["cy"]
    sx = (box["w"] / 2) / abs(dx) if dx else float("inf")
    sy = (box["h"] / 2) / abs(dy) if dy else float("inf")
    s = min(sx, sy)
    return box["cx"] + dx * s, box["cy"] + dy * s


def er_edge(a, b, e):
    bend = e.get("bend", 0)
    r = lambda v: round(v, 1)
    if e.get("route") == "straight":
        p0, p3 = clip(a, (b["cx"], b["cy"])), clip(b, (a["cx"], a["cy"]))
        return f"M{r(p0[0])},{r(p0[1])} L{r(p3[0])},{r(p3[1])}", ((p0[0] + p3[0]) / 2, (p0[1] + p3[1]) / 2)
    if a["col"] == b["col"]:
        if not bend:
            top, bot = (a, b) if a["cy"] < b["cy"] else (b, a)
            p0, p3 = (top["cx"], top["y"] + top["h"]), (bot["cx"], bot["y"])
            return f"M{r(p0[0])},{r(p0[1])} L{r(p3[0])},{r(p3[1])}", ((p0[0] + p3[0]) / 2, (p0[1] + p3[1]) / 2)
        side = 1 if a["col"] >= 2 else -1
        off = side * (34 + 26 * bend)
        p0 = (a["cx"] + side * a["w"] / 2, a["cy"])
        p3 = (b["cx"] + side * b["w"] / 2, b["cy"])
        p1, p2 = (p0[0] + off, p0[1]), (p3[0] + off, p3[1])
    elif a["row"] == b["row"]:
        if not bend:
            left, right = (a, b) if a["cx"] < b["cx"] else (b, a)
            p0, p3 = (left["cx"] + left["w"] / 2, left["cy"]), (right["cx"] - right["w"] / 2, right["cy"])
            return f"M{r(p0[0])},{r(p0[1])} L{r(p3[0])},{r(p3[1])}", ((p0[0] + p3[0]) / 2, (p0[1] + p3[1]) / 2)
        lift = 52 + 36 * bend
        p0 = (a["cx"] + 24 * (bend - 1), a["y"])
        p3 = (b["cx"], b["y"])
        p1, p2 = (p0[0], p0[1] - lift), (p3[0], p3[1] - lift)
    else:
        dirx = 1 if b["cx"] > a["cx"] else -1
        diry = 1 if b["cy"] > a["cy"] else -1
        p0 = (a["cx"] + dirx * a["w"] / 2, a["cy"])
        p3 = (b["cx"], b["cy"] - diry * b["h"] / 2)
        k = 0.6 * min(abs(p3[0] - p0[0]), abs(p3[1] - p0[1])) + 20
        p1, p2 = (p0[0] + dirx * k, p0[1]), (p3[0], p3[1] - diry * k)
    mid = cubic(p0, p1, p2, p3)
    d = f"M{r(p0[0])},{r(p0[1])} C{r(p1[0])},{r(p1[1])} {r(p2[0])},{r(p2[1])} {r(p3[0])},{r(p3[1])}"
    return d, mid


def er_layout(data):
    boxes = er_boxes(data)
    edges = []
    for e in data["edges"]:
        d, (mx, my) = er_edge(boxes[e["from"]], boxes[e["to"]], e)
        edges.append({"from": e["from"], "to": e["to"], "d": d, "lx": round(mx, 1), "ly": round(my, 1)})
    fx, fy, fw, fh = ER["frame"]
    return {"w": ER["w"], "h": ER["h"], "top": 104, "frame": {"x": fx, "y": fy, "w": fw, "h": fh},
            "nodes": {k: {kk: v[kk] for kk in ("x", "y", "w", "h")} for k, v in boxes.items()}, "edges": edges}


def text_w(s, size):
    return sum(size if ord(c) > 0x2000 else size * 0.56 for c in s)


def er(t):
    data = json.loads(ER_JSON.read_text(encoding="utf-8"))
    lay = er_layout(data)
    w, h = lay["w"], lay["h"]
    b = [head(t, "中身のつながり", "スキルが扱うものと、その関係。箱の上の小さな字は役割、ライムの札はあなたの出番", w)]
    f = lay["frame"]
    b.append(f'<rect x="{f["x"]}" y="{f["y"]}" width="{f["w"]}" height="{f["h"]}" rx="10" fill="none" stroke="{t["rule"]}"/>')
    b.append(text(f["x"] + f["w"] - 20, f["y"] + f["h"] - 18, data["repo"]["name"]["ja"], 13, t["num"], 500, "end"))
    for e in lay["edges"]:
        b.append(f'<path d="{e["d"]}" fill="none" stroke="{t["num"]}" stroke-width="1.2"/>')
    labels = {(e["from"], e["to"]): e["label"]["ja"] for e in data["edges"]}
    for e in lay["edges"]:
        s = labels[(e["from"], e["to"])]
        if not s:
            continue
        lw = text_w(s, 13) + 10
        b.append(f'<rect x="{e["lx"] - lw / 2}" y="{e["ly"] - 11}" width="{lw}" height="22" rx="11" fill="{t["bg"]}"/>')
        b.append(text(e["lx"], e["ly"] + 4.5, s, 13, t["sub"], 400, "middle"))
    for nd in data["nodes"]:
        bx = lay["nodes"][nd["id"]]
        b.append(f'<rect x="{bx["x"]}" y="{bx["y"]}" width="{bx["w"]}" height="{bx["h"]}" rx="6" fill="{t["card"]}" stroke="{t["rule"]}"/>')
        b.append(text(bx["x"] + 14, bx["y"] + 20, data["cats"][nd["cat"]]["ja"], 11, t["num"], 500))
        b.append(text(bx["x"] + 14, bx["y"] + 43, nd["name"]["ja"], 16, t["ink"], 700))
        if nd["you"]:
            s = data["you"][nd["you"]]["ja"].replace("あなたが", "")
            pw = text_w(s, 11) + 14
            px = bx["x"] + bx["w"] - pw - 8
            b.append(f'<rect x="{px}" y="{bx["y"] + 8}" width="{pw}" height="18" rx="9" fill="{t["accent"]}"/>')
            b.append(text(px + pw / 2, bx["y"] + 21, s, 11, t["accent_ink"], 700, "middle"))
    return svg(w, h, t, "".join(b))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    layout = json.dumps(er_layout(json.loads(ER_JSON.read_text(encoding="utf-8"))), ensure_ascii=False, indent=1) + "\n"
    if "--check" in sys.argv:
        if ER_LAYOUT.read_text(encoding="utf-8").replace("\r\n", "\n") != layout:
            print("NG: site/assets/er-layout.json is stale (run scripts/make_diagrams.py)")
            sys.exit(1)
        print("OK: er-layout.json is up to date")
        return
    ER_LAYOUT.write_text(layout, encoding="utf-8", newline="\n")
    for name, fn in (("hero", hero), ("er", er), ("flow", flow), ("gates", gates), ("m365", m365)):
        for theme, t in THEMES.items():
            (OUT / f"{name}-{theme}.svg").write_text(fn(t), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
