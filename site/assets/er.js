const NS = "http://www.w3.org/2000/svg";
const REPO_URL = "https://github.com/kotaooka/app-dev-workflow/blob/main/";

function el(tag, attrs = {}, text) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text !== undefined) e.textContent = text;
  return e;
}

function html(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

export async function initER(strings, getLang) {
  const svg = document.getElementById("er");
  const panel = document.getElementById("er-panel");
  const status = document.getElementById("er-status");
  if (!svg || !panel) return () => {};
  let data, lay;
  try {
    [data, lay] = await Promise.all(
      ["assets/er.json", "assets/er-layout.json"].map((u) => fetch(u).then((r) => r.json()))
    );
  } catch (e) {
    return () => {};
  }
  const nodes = Object.fromEntries(data.nodes.map((n) => [n.id, n]));
  const links = {};
  data.edges.forEach((e, i) => {
    (links[e.from] ||= []).push([i, e.to]);
    (links[e.to] ||= []).push([i, e.from]);
  });
  let selected = null;
  const f = lay.frame;
  svg.setAttribute("viewBox", `0 ${lay.top} ${lay.w} ${lay.h - lay.top}`);

  function render() {
    const lang = getLang();
    svg.replaceChildren();
    svg.append(el("rect", { class: "er-box", x: f.x, y: f.y, width: f.w, height: f.h, rx: 10 }));
    const frame = el("g", { class: "er-frame", "data-k": "REPO", tabindex: "0", role: "button" });
    frame.append(
      el("rect", { class: "hit", x: f.x + f.w - 180, y: f.y + f.h - 62, width: 170, height: 58, rx: 6 }),
      el("text", { x: f.x + f.w - 20, y: f.y + f.h - 18, "text-anchor": "end" }, data.repo.name[lang])
    );
    frame.setAttribute("aria-label", data.repo.name[lang]);
    const edgeG = el("g");
    const labelG = el("g");
    lay.edges.forEach((g, i) => {
      edgeG.append(el("path", { d: g.d, class: "er-edge", "data-i": i }));
      const s = data.edges[i].label[lang];
      if (!s) return;
      const lg = el("g", { class: "er-label", "data-i": i });
      const t = el("text", { x: g.lx, y: g.ly + 4.5, "text-anchor": "middle" }, s);
      lg.append(el("rect", { x: g.lx, y: g.ly - 11, width: 0, height: 22, rx: 11 }), t);
      labelG.append(lg);
    });
    svg.append(edgeG);
    const nodeG = el("g");
    for (const n of data.nodes) {
      const b = lay.nodes[n.id];
      const g = el("g", { class: "er-node", "data-k": n.id, tabindex: "0", role: "button" });
      const you = n.you ? data.you[n.you][lang] : "";
      g.setAttribute("aria-label", n.name[lang] + (you ? (lang === "ja" ? `（${you}）` : ` (${you})`) : ""));
      g.append(
        el("rect", { class: "box", x: b.x, y: b.y, width: b.w, height: b.h, rx: 6 }),
        el("text", { class: "cat", x: b.x + 14, y: b.y + 20 }, data.cats[n.cat][lang]),
        el("text", { class: "name", x: b.x + 14, y: b.y + 43 }, n.name[lang])
      );
      if (n.you) g.append(el("circle", { class: "you", cx: b.x + b.w - 14, cy: b.y + 16, r: 5 }));
      nodeG.append(g);
    }
    svg.append(nodeG, labelG, frame);
    fitLabels();
    svg.querySelectorAll("[data-k]").forEach((g) => {
      g.addEventListener("click", () => select(g.dataset.k));
      g.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          select(g.dataset.k);
        }
      });
    });
    select(selected, true);
  }

  function fitLabels() {
    svg.querySelectorAll(".er-label").forEach((lg) => {
      const t = lg.querySelector("text");
      const w = t.getComputedTextLength() + 12;
      const r = lg.querySelector("rect");
      r.setAttribute("x", Number(t.getAttribute("x")) - w / 2);
      r.setAttribute("width", w);
    });
  }

  function select(k, keep) {
    if (!keep && k === selected) k = null;
    selected = k;
    const near = new Set(k && k !== "REPO" ? [k, ...(links[k] || []).map(([, o]) => o)] : []);
    const edges = new Set(k && k !== "REPO" ? (links[k] || []).map(([i]) => String(i)) : []);
    svg.classList.toggle("focus", Boolean(k));
    svg.querySelectorAll(".er-node").forEach((g) => {
      const id = g.dataset.k;
      g.classList.toggle("sel", id === k);
      g.classList.toggle("near", near.has(id) && id !== k);
      g.classList.toggle("dim", Boolean(k) && k !== "REPO" && !near.has(id));
      g.setAttribute("aria-pressed", String(id === k));
    });
    const fr = svg.querySelector(".er-frame");
    fr.classList.toggle("sel", k === "REPO");
    fr.setAttribute("aria-pressed", String(k === "REPO"));
    svg.querySelectorAll(".er-edge, .er-label").forEach((p) => {
      p.classList.toggle("on", edges.has(p.dataset.i));
      p.classList.toggle("dim", Boolean(k) && k !== "REPO" && !edges.has(p.dataset.i));
    });
    show(k);
  }

  function show(k) {
    const lang = getLang();
    const s = strings[lang];
    panel.replaceChildren();
    if (status) status.textContent = k ? (k === "REPO" ? data.repo : nodes[k]).name[lang] : "";
    if (!k) {
      const intro = html("div", "er-intro");
      intro.append(html("p", "er-hint", s["map.hint"]));
      const lg = html("p", "er-legend");
      lg.append(html("i"), document.createTextNode(s["map.you"]));
      intro.append(lg);
      panel.append(intro);
      return;
    }
    const n = k === "REPO" ? { ...data.repo, cat: "base" } : nodes[k];
    const about = html("div");
    about.append(html("p", "er-cat", data.cats[n.cat][lang]), html("h3", "", n.name[lang]));
    if (n.you) about.append(html("p", "er-you", data.you[n.you][lang]));
    about.append(html("p", "er-desc", n.desc[lang]));
    panel.append(about);
    const rel = links[k] || [];
    const linkBox = html("div");
    panel.append(linkBox);
    if (rel.length) {
      linkBox.append(html("p", "er-sub", s["map.links"]));
      const ul = html("ul", "er-links");
      for (const [i, other] of rel) {
        const e = data.edges[i];
        const li = html("li");
        const b = html("button", "", nodes[other].name[lang]);
        b.type = "button";
        b.addEventListener("click", () => {
          select(other);
          const target = svg.querySelector(`[data-k="${other}"]`);
          target?.focus({ preventScroll: true });
          target?.scrollIntoView({ block: "nearest", inline: "center" });
        });
        li.append(b);
        if (e.label[lang]) li.append(html("span", "", e.from === k ? `→ ${e.label[lang]}` : `← ${e.label[lang]}`));
        ul.append(li);
      }
      linkBox.append(ul);
    }
    const fileBox = html("div");
    fileBox.append(html("p", "er-sub", s["map.files"]));
    const fl = html("ul", "er-files");
    for (const file of n.files) {
      const li = html("li");
      const a = html("a", "", file.path);
      a.href = REPO_URL + file.path;
      a.target = "_blank";
      a.rel = "noopener";
      li.append(a, html("span", "", file.note[lang]));
      fl.append(li);
    }
    fileBox.append(fl);
    panel.append(fileBox);
  }

  render();
  if (document.fonts) document.fonts.ready.then(fitLabels);
  return render;
}
