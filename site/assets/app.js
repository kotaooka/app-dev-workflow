import { STRINGS, pickLang } from "./i18n.js";

const root = document.documentElement;
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
const motion = !reduced && "IntersectionObserver" in window;
if (motion) root.classList.add("motion");

function store(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch (e) {
    return null;
  }
  return null;
}

function splitWords(el, lang) {
  const text = el.textContent;
  const seg = "Segmenter" in Intl ? new Intl.Segmenter(lang, { granularity: "word" }) : null;
  const parts = seg ? [...seg.segment(text)].map((s) => s.segment) : text.split(/(\s+)/);
  el.textContent = "";
  for (const p of parts) {
    if (!p.trim()) {
      el.append(p);
      continue;
    }
    const s = document.createElement("span");
    s.className = "w";
    s.textContent = p;
    el.append(s);
  }
}

const fill = document.getElementById("fill");

function updateFill() {
  const words = fill.querySelectorAll(".w");
  if (!motion) {
    words.forEach((w) => w.classList.add("lit"));
    return;
  }
  const r = fill.getBoundingClientRect();
  const start = innerHeight * 0.85;
  const end = innerHeight * 0.35;
  const p = Math.min(1, Math.max(0, (start - r.top) / (start - end + r.height * 0.6)));
  const n = Math.round(p * words.length);
  words.forEach((w, i) => w.classList.toggle("lit", i < n));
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
  const btn = document.getElementById("lang");
  btn.textContent = lang === "ja" ? "EN" : "JA";
  btn.setAttribute("aria-label", lang === "ja" ? "English" : "日本語");
  splitWords(fill, lang);
  updateFill();
}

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

document.querySelectorAll(".matrix i").forEach((c, k) => c.style.setProperty("--k", k));

const bar = document.querySelector(".bar");
const count = document.getElementById("count");
const steps = [...document.querySelectorAll("#steps li")];

function onScroll() {
  bar.classList.toggle("scrolled", scrollY > 8);
  updateFill();
}
addEventListener("scroll", onScroll, { passive: true });
addEventListener("resize", updateFill);
onScroll();

if (motion) {
  const io = new IntersectionObserver(
    (entries) => {
      for (const e of entries) {
        if (e.isIntersecting) {
          e.target.classList.add("in");
          io.unobserve(e.target);
        }
      }
    },
    { rootMargin: "0px 0px -12% 0px" }
  );
  document.querySelectorAll(".reveal").forEach((el) => io.observe(el));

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
} else {
  document.querySelectorAll(".reveal").forEach((el) => el.classList.add("in"));
}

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
