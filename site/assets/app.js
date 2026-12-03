import { STRINGS, pickLang } from "./i18n.js";

const root = document.documentElement;
// .motion は head の中で付ける（最初の描画の前に、出てくる前の状態にするため）
const motion = root.classList.contains("motion");

function store(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch (e) {
    return null;
  }
  return null;
}

function applyLang(lang) {
  const s = STRINGS[lang];
  root.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.innerHTML = s[el.dataset.i18n];
  });
  document.querySelectorAll("[data-i18n-label]").forEach((el) => {
    el.setAttribute("aria-label", s[el.dataset.i18nLabel]);
  });
  document.querySelectorAll("[data-i18n-alt]").forEach((el) => {
    el.alt = s[el.dataset.i18nAlt];
  });
  const btn = document.getElementById("lang");
  btn.textContent = lang === "ja" ? "EN" : "JA";
  btn.setAttribute("aria-label", lang === "ja" ? "English" : "日本語");
}

// デザイン案：A・B・C の切り替え。画像はページのテーマに合わせる
const tabs = [...document.querySelectorAll(".tab")];
const shot = document.getElementById("shot");
const shotImg = document.getElementById("shot-img");
const shotLink = document.getElementById("shot-link");
let design = "a";
let swapping = 0;

function showDesign(d, focus) {
  design = d;
  tabs.forEach((t) => {
    const on = t.dataset.d === d;
    t.setAttribute("aria-selected", on);
    t.tabIndex = on ? 0 : -1;
    if (on && focus) t.focus();
    document.getElementById(`spec-${t.dataset.d}`).hidden = !on;
  });
  shot.setAttribute("aria-labelledby", `tab-${d}`);
  shotImg.dataset.i18nAlt = `ds.alt.${d}`;
  shotImg.alt = STRINGS[lang][`ds.alt.${d}`];
  updateShot();
}

function updateShot() {
  const base = `assets/samples/kanban-${design}-${root.dataset.theme === "light" ? "light" : "dark"}`;
  const src = `${base}.webp`;
  const srcset = `${base}-960.webp 960w, ${src} 1600w`;
  shotLink.href = src;
  if (shotImg.getAttribute("src") === src) return;
  const apply = () => {
    shotImg.srcset = srcset;
    shotImg.src = src;
  };
  const n = ++swapping;
  if (!motion) {
    apply();
    return;
  }
  // 薄くしてから差し替える。次の画像は読み終えてから出す
  shot.classList.add("swap");
  const next = new Image();
  next.sizes = shotImg.sizes;
  next.srcset = srcset;
  next.src = src;
  Promise.all([next.decode().catch(() => {}), new Promise((r) => setTimeout(r, 180))]).then(() => {
    if (n !== swapping) return;
    apply();
    shot.classList.remove("swap");
  });
}

tabs.forEach((t, i) => {
  t.addEventListener("click", () => showDesign(t.dataset.d));
  t.addEventListener("keydown", (e) => {
    const k = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1, Home: -i, End: tabs.length - 1 - i }[e.key];
    if (k === undefined) return;
    e.preventDefault();
    showDesign(tabs[(i + k + tabs.length) % tabs.length].dataset.d, true);
  });
});
if (root.dataset.theme === "light") updateShot();

let lang = pickLang(store("adw-lang"), navigator.languages);
applyLang(lang);
delete root.dataset.pending;

document.getElementById("lang").addEventListener("click", () => {
  lang = lang === "ja" ? "en" : "ja";
  store("adw-lang", lang);
  applyLang(lang);
});

document.getElementById("theme").addEventListener("click", () => {
  const next = root.dataset.theme === "dark" ? "light" : "dark";
  root.dataset.theme = next;
  store("adw-theme", next);
  updateShot();
});

document.querySelectorAll("[data-copy]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const src = document.getElementById(btn.dataset.copy);
    try {
      await navigator.clipboard.writeText(src.textContent);
      btn.textContent = STRINGS[lang]["in.copied"];
      setTimeout(() => (btn.textContent = STRINGS[lang]["in.copy"]), 1800);
    } catch (e) {
      const range = document.createRange();
      range.selectNodeContents(src);
      getSelection().removeAllRanges();
      getSelection().addRange(range);
    }
  });
});

const bar = document.querySelector(".bar");
const onScroll = () => bar.classList.toggle("scrolled", scrollY > 8);
addEventListener("scroll", onScroll, { passive: true });
onScroll();

// 流れ：画面の中ほどにある工程の番号を左に出す（スクロールへの反応）
const count = document.getElementById("count");
const steps = [...document.querySelectorAll("#steps li")];
if ("IntersectionObserver" in window) {
  const stepIO = new IntersectionObserver(
    (entries) => {
      for (const e of entries) {
        if (!e.isIntersecting) continue;
        steps.forEach((s) => s.classList.toggle("active", s === e.target));
        if (count.textContent !== e.target.dataset.n) {
          count.textContent = e.target.dataset.n;
          count.classList.remove("tick");
          void count.offsetWidth;
          count.classList.add("tick");
        }
      }
    },
    { rootMargin: "-45% 0px -45% 0px" }
  );
  steps.forEach((s) => stepIO.observe(s));
  steps[0].classList.add("active");
}

// スクロールで現れる：見出し・要約・工程・成果物・入れ方
document.querySelectorAll(".matrix i").forEach((c, k) => c.style.setProperty("--k", k));
if (motion) {
  const targets = document.querySelectorAll(".say, .sec-title, .steps li, .plate, .designs-note, .shot, .picks, .way, .usage");
  document.querySelectorAll(".plates, .ways").forEach((g) =>
    [...g.children].forEach((c, i) => c.style.setProperty("--d", `${(i % (g.classList.contains("ways") ? 3 : 2)) * 90}ms`))
  );
  const io = new IntersectionObserver(
    (entries) => {
      for (const e of entries) {
        if (!e.isIntersecting) continue;
        e.target.classList.add("in");
        io.unobserve(e.target);
      }
    },
    { rootMargin: "0px 0px -8% 0px" }
  );
  targets.forEach((el) => {
    el.classList.add("reveal");
    io.observe(el);
  });
}

// 会話の記録：順に流れる
const lines = [...document.getElementById("log").children];
if (!motion) {
  lines.forEach((li) => li.classList.add("on"));
} else {
  let i = 0;
  const step = () => {
    if (i < lines.length) {
      lines[i].classList.add("on");
      i += 1;
      setTimeout(step, lines[i - 1].classList.contains("you") ? 1200 : 800);
    } else {
      setTimeout(() => {
        lines.forEach((li) => li.classList.remove("on"));
        i = 0;
        setTimeout(step, 700);
      }, 4500);
    }
  };
  setTimeout(step, 900);
}
