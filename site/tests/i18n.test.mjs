import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { STRINGS, pickLang } from "../assets/i18n.js";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const keys = (attr) => [...html.matchAll(new RegExp(`${attr}="([^"]+)"`, "g"))].map((m) => m[1]);

test("ページで使うすべての文言に日本語と英語がある", () => {
  for (const attr of ["data-i18n", "data-i18n-label", "data-i18n-alt"]) {
    for (const k of keys(attr)) {
      assert.ok(STRINGS.ja[k], `ja missing ${k}`);
      assert.ok(STRINGS.en[k], `en missing ${k}`);
    }
  }
});

test("日本語と英語で同じ見出しの組がそろっている", () => {
  assert.deepEqual(Object.keys(STRINGS.ja).sort(), Object.keys(STRINGS.en).sort());
});

test("HTML に直接書いた日本語は辞書の日本語と同じ", () => {
  for (const m of html.matchAll(/<(\w+)[^>]*?data-i18n="([^"]+)"[^>]*>([^<]*)<\/\1>/g)) {
    const text = m[3].trim();
    if (text) assert.equal(STRINGS.ja[m[2]].replace(/<br>/g, ""), text, m[2]);
  }
});

test("言語の選び方：保存した値、なければブラウザの言語", () => {
  assert.equal(pickLang("en", ["ja-JP"]), "en");
  assert.equal(pickLang("ja", ["en-US"]), "ja");
  assert.equal(pickLang(null, ["ja-JP", "en"]), "ja");
  assert.equal(pickLang(null, ["en-US"]), "en");
  assert.equal(pickLang("fr", ["de-DE"]), "en");
  assert.equal(pickLang(null, []), "ja");
});

test("版番号の埋め込み先が残っている（公開のときに置き換える）", () => {
  assert.ok(html.includes("v__VERSION__"));
  assert.ok(html.includes("app-dev-workflow-v__VERSION__.skill"));
});
