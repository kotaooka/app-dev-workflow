"""README の図を作る。色と組みは紹介ページ（site/）にそろえる。

- 地は墨（ダーク）と生成り（ライト）、罫は細い 1 本、角は小さく、影・光・グラデーションは使わない
- ライムは「利用者の出番」だけに使う（紹介ページと同じ意味）
- 書体は埋め込まず、閲覧する端末の書体で描く
"""

from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
WEIGHT = {400: 400, 500: 400, 600: 600, 700: 700, 800: 700, 900: 700}

# site/assets/style.css と同じ値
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

SANS = "'Segoe UI','Yu Gothic UI','Hiragino Sans','Noto Sans JP',system-ui,sans-serif"
MONO = "Consolas,'SF Mono',Menlo,ui-monospace,monospace"


def text(x, y, s, size, fill, weight=400, anchor="start", family=SANS, extra=""):
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{WEIGHT[weight]}" fill="{fill}" text-anchor="{anchor}" {extra}>{escape(s)}</text>'


def svg(w, h, t, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
        f'<rect width="{w}" height="{h}" rx="10" fill="{t["bg"]}"/>{body}</svg>'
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


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("flow", flow), ("gates", gates), ("m365", m365)):
        for theme, t in THEMES.items():
            (OUT / f"{name}-{theme}.svg").write_text(fn(t), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
