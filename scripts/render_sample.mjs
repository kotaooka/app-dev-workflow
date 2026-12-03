// README のデザイン案の見本（docs/sample/）を PNG に撮る。Playwright と Google Fonts への接続が要る。
// 使い方：node scripts/render_sample.mjs  （Playwright が見つからなければ NODE_PATH で場所を渡す）
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
import { dirname, join } from "node:path";
import { mkdirSync } from "node:fs";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const out = join(root, "docs", "images", "sample");
mkdirSync(out, { recursive: true });

const browser = await chromium.launch(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {});
const page = await browser.newPage({ viewport: { width: 1600, height: 940 }, deviceScaleFactor: 1 });

async function shot(file, query, name, size) {
  if (size) await page.setViewportSize(size);
  await page.goto(pathToFileURL(join(root, "docs", "sample", file)).href + query);
  await page.waitForSelector("body[data-ready]");
  await page.evaluate(() => document.fonts.ready);
  const missing = await page.evaluate(() => [...document.fonts].filter((f) => f.status === "error").map((f) => f.family));
  if (missing.length) throw new Error(`fonts failed to load: ${missing.join(", ")}`);
  await page.screenshot({ path: join(out, name) });
  console.log(name);
}

for (const d of ["a", "b", "c"]) {
  for (const t of ["light", "dark"]) await shot("kanban.html", `?d=${d}&t=${t}`, `kanban-${d}-${t}.png`, { width: 1600, height: 940 });
}
for (const t of ["light", "dark"]) await shot("icons.html", `?t=${t}`, `icons-${t}.png`, { width: 1200, height: 520 });
await shot("logo.html", "", "logos.png", { width: 1600, height: 900 });

// 紹介ページ用：案ごとのロゴ（明るい地・暗い地）とアイコンを切り出す（2 倍の解像度）
const hi = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 2 });
await hi.goto(pathToFileURL(join(root, "docs", "sample", "logo.html")).href);
await hi.waitForSelector("body[data-ready]");
await hi.evaluate(() => document.fonts.ready);
await hi.addStyleTag({ content: ".panel small { display: none; } .panel { border-radius: 0; box-shadow: none !important; }" });
for (const d of ["a", "b", "c"]) {
  for (const t of ["light", "dark"]) {
    await hi.locator(`.row.${d} .panel.${t}`).screenshot({ path: join(out, `logo-${d}-${t}.png`) });
    console.log(`logo-${d}-${t}.png`);
  }
  await hi.locator(`.row.${d} .i96 .icon`).screenshot({ path: join(out, `icon-${d}.png`), omitBackground: true });
  console.log(`icon-${d}.png`);
}
await browser.close();
