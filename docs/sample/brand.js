// 見本のアプリ「Cadence」のロゴ。kanban.html・icons.html・logo.html で共通に使う（file:// でも読めるよう素のスクリプト）
// 考え方：Cadence＝チームのリズム。A は一段ずつ高くなる付箋、B は拍のように並ぶバー、C はマーカーの「C」から抜ける ✓
(() => {
  const A = ({ n1 = "#ffd36e", n2 = "#ff8a65", n3 = "#7cc79a", tape = "rgba(255,255,255,.7)" } = {}) => `
    <g transform="rotate(-7 15 44)"><rect x="4" y="31" width="19" height="25" rx="1.5" fill="${n1}"/><rect x="8" y="28" width="11" height="5" fill="${tape}"/></g>
    <g transform="rotate(4 32 38)"><rect x="22.5" y="20" width="19" height="36" rx="1.5" fill="${n2}"/><rect x="26.5" y="17" width="11" height="5" fill="${tape}"/></g>
    <g transform="rotate(-3 50 32)"><rect x="41" y="8" width="19" height="48" rx="1.5" fill="${n3}"/><rect x="45" y="5" width="11" height="5" fill="${tape}"/></g>`;
  const B = ({ bar = "#8b93a3", hot = "#6aa8ff", base = null } = {}) => `
    <rect x="9" y="36" width="8" height="16" rx="3" fill="${bar}"/>
    <rect x="21" y="24" width="8" height="28" rx="3" fill="${bar}"/>
    <rect x="33" y="31" width="8" height="21" rx="3" fill="${bar}"/>
    <rect x="45" y="12" width="8" height="40" rx="3" fill="${hot}"/>
    ${base ? `<rect x="7" y="55" width="48" height="2.5" rx="1.25" fill="${base}"/>` : ""}`;
  const C = ({ arc = "#1f5fd1", tick = "#d1452f" } = {}) => `
    <path d="M46.1 18.5 A21 21 0 1 0 46.1 45.5" fill="none" stroke="${arc}" stroke-width="6.5" stroke-linecap="round"/>
    <path d="M21 33 L29.5 41.5 L54 15" fill="none" stroke="${tick}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>`;

  const mark = (d, o) => `<svg class="mark" viewBox="0 0 64 64">${{ a: A, b: B, c: C }[d](o)}</svg>`;

  // アプリのアイコン：地の上に印を置く（108 の格子、見える範囲は中央の 72）
  const ICON = {
    a: { bg: "#b8875a", o: {} },
    b: { bg: "#3a4660", o: { bar: "#aab3c4", hot: "#7db4ff" } },
    c: { bg: "#1f5fd1", o: { arc: "#ffffff", tick: "#ffd36e" } },
  };
  const icon = (d, { shape = "squircle", mono = false } = {}) => {
    const k = ICON[d];
    const o = mono
      ? { n1: "var(--mono)", n2: "var(--mono)", n3: "var(--mono)", tape: "var(--mono-bg)", bar: "var(--mono)", hot: "var(--mono)", arc: "var(--mono)", tick: "var(--mono)" }
      : k.o;
    const bg = mono ? "var(--mono-bg)" : k.bg;
    const clip = shape === "circle" ? '<circle cx="54" cy="54" r="54"/>' : '<rect width="108" height="108" rx="26"/>';
    const id = "c" + Math.random().toString(36).slice(2, 8);
    return `<svg class="icon" viewBox="0 0 108 108"><clipPath id="${id}">${clip}</clipPath><g clip-path="url(#${id})"><rect width="108" height="108" fill="${bg}"/><g transform="translate(24 24) scale(0.94)">${{ a: A, b: B, c: C }[d](o)}</g></g></svg>`;
  };

  // ワードマーク（印＋名前）
  const swoosh = (color) => `<svg class="swoosh" viewBox="0 0 200 18" preserveAspectRatio="none"><path d="M4 12 C 50 4, 120 3, 196 9" fill="none" stroke="${color}" stroke-width="4.5" stroke-linecap="round"/></svg>`;
  const word = (d, o = {}) => {
    if (d === "b") return `<span class="wm wm-b">${mark("b", o)}<span>cadence<i>_</i></span></span>`;
    if (d === "c") return `<span class="wm wm-c">${mark("c", o)}<span>Cadence${swoosh(o.tick || "#d1452f")}</span></span>`;
    return `<span class="wm wm-a">${mark("a", o)}<span>Cadence</span></span>`;
  };

  window.BRAND = { mark, icon, word };
})();
