# 紹介ページ 仕様

## 目的
app-dev-workflow スキルが何をして、何が手に入るかを一目で伝え、Release の `.skill` を入手してもらう。

## 使う人・場面
スキルを知らない人が、GitHub の README より先に開く。スマホでも PC でも見る。

## 機能
- 1 ページ。見出しと誘導、要約の文章、10 工程の流れ、手に入る成果物の見本（仕様書・画面の検査・レビュー・リリース）、3 つの入れ方
- 日本語と英語の切り替え（保存した選択、無ければブラウザの言語）。ダークとライトの切り替え（保存した選択、無ければ端末の設定）
- 版番号とリポジトリへのリンクを表示する。版番号は公開のときに SKILL.md の `metadata.version` から入れる
- 一番の誘導は最新の Release の `.skill` のダウンロード

## 初版でやらないこと
ブログ、検索、解析、外部の API の呼び出し。

## 画面と操作
ほぼ黒の地（ライトでは明るい灰白）に、差し色はライム 1 色。見出しは M PLUS 1（日本語）と Geist（英語）、等幅は Geist Mono。見せ場は、スクロールに合わせて言葉が墨に染まる要約の文章と、番号が固定されたまま進む工程の流れ。光のぼかし・方眼・カードの格子は使わない。端末の「動きを減らす」設定ではすべての動きを止める。

## 動かす環境
GitHub Pages（`https://kotaooka.github.io/app-dev-workflow/`）。素の HTML・CSS・JS、ビルドは版番号の置き換えだけ。

## 外部への送信
無い。書体（Geist・Geist Mono・M PLUS 1、SIL Open Font License 1.1）は使う文字だけに絞って同梱する（`scripts/site_fonts.py` で作り直す）。

## 完了の条件と確かめ方
| 条件 | 確かめ方 |
|---|---|
| すべての文言に日本語と英語がある | `node --test site/tests/i18n.test.mjs` |
| 同梱した M PLUS 1 にすべての日本語の文字がある | `python scripts/site_fonts.py --check` |
| 4 つの幅 × ライト・ダークで、はみ出し・押せる大きさ・コントラスト・速さの基準を満たす | `assets/check-web.mjs` で FAIL 0 |
| 言語を切り替えてもレイアウトがずれない（CLS） | 英語のブラウザで開いて check-web の CLS |
| 版番号とダウンロードのリンクが今の版になる | `scripts/build_site.sh` の出力に `__VERSION__` が残らない |
| main へのマージで公開される | `.github/workflows/pages.yml` の実行と公開の URL |
