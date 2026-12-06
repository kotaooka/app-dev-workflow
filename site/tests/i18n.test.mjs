import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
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

const er = JSON.parse(readFileSync(new URL("../assets/er.json", import.meta.url), "utf8"));
const layout = JSON.parse(readFileSync(new URL("../assets/er-layout.json", import.meta.url), "utf8"));

test("関係図のすべての文言に日本語と英語がある", () => {
  const both = (v, where) => {
    assert.equal(typeof v.ja, "string", `${where} ja`);
    assert.equal(typeof v.en, "string", `${where} en`);
    assert.equal(Boolean(v.ja), Boolean(v.en), `${where} は片方だけ空`);
  };
  for (const [k, v] of Object.entries(er.cats)) both(v, `cats.${k}`);
  for (const [k, v] of Object.entries(er.you)) both(v, `you.${k}`);
  for (const n of [...er.nodes, er.repo]) {
    both(n.name, n.id || "repo");
    both(n.desc, n.id || "repo");
    for (const f of n.files) both(f.note, `${n.id || "repo"} ${f.path}`);
  }
  er.edges.forEach((e, i) => both(e.label, `edge ${i}`));
});

test("関係図の受け持つファイルはリポジトリにある", () => {
  for (const n of [...er.nodes, er.repo]) {
    for (const f of n.files) {
      assert.ok(existsSync(new URL(`../../${f.path}`, import.meta.url)), `${n.id || "repo"}: ${f.path}`);
    }
  }
});

test("関係図の線は箱どうしをつなぎ、配置は er.json と合っている", () => {
  const ids = new Set(er.nodes.map((n) => n.id));
  for (const e of er.edges) {
    assert.ok(ids.has(e.from) && ids.has(e.to), `${e.from} → ${e.to}`);
  }
  assert.deepEqual(Object.keys(layout.nodes).sort(), [...ids].sort());
  assert.deepEqual(layout.edges.map((e) => `${e.from}>${e.to}`), er.edges.map((e) => `${e.from}>${e.to}`));
});
