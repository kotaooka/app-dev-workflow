import { STRINGS, pickLang } from "./i18n.js";

const root = document.documentElement;
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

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
    const text = document.getElementById(btn.dataset.copy).textContent;
    try {
      await navigator.clipboard.writeText(text);
      btn.textContent = STRINGS[lang]["in.copied"];
      setTimeout(() => (btn.textContent = STRINGS[lang]["in.copy"]), 1800);
    } catch (e) {
      const range = document.createRange();
      range.selectNodeContents(document.getElementById(btn.dataset.copy));
      getSelection().removeAllRanges();
      getSelection().addRange(range);
    }
  });
});

const bar = document.querySelector(".bar");
const onScroll = () => bar.classList.toggle("scrolled", scrollY > 8);
addEventListener("scroll", onScroll, { passive: true });
onScroll();

const reveals = document.querySelectorAll(".reveal");
reveals.forEach((el) => [...el.children].forEach((c, i) => c.style.setProperty("--i", i)));
document.querySelectorAll(".grid8 i").forEach((c, k) => c.style.setProperty("--k", k));
if (reduced || !("IntersectionObserver" in window)) {
  reveals.forEach((el) => el.classList.add("in"));
} else {
  root.classList.add("motion");
  const io = new IntersectionObserver(
    (entries) => {
      for (const e of entries) {
        if (e.isIntersecting) {
          e.target.classList.add("in");
          io.unobserve(e.target);
        }
      }
    },
    { rootMargin: "0px 0px -10% 0px" }
  );
  reveals.forEach((el) => io.observe(el));
}

const log = document.getElementById("log");
const lines = [...log.children];
if (reduced) {
  lines.forEach((li) => li.classList.add("on"));
} else {
  let i = 0;
  const step = () => {
    if (i < lines.length) {
      lines[i].classList.add("on");
      i += 1;
      setTimeout(step, lines[i - 1].classList.contains("gate") ? 1100 : 700);
    } else {
      setTimeout(() => {
        lines.forEach((li) => li.classList.remove("on"));
        i = 0;
        setTimeout(step, 600);
      }, 4200);
    }
  };
  setTimeout(step, 500);
}
