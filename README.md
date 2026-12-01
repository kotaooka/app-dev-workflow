# app-dev-workflow

Claude にアプリを作らせるときの進め方をまとめた Agent Skill（Claude のスキル）。Web・Android（スマホ・Fire TV）・デスクトップ・CLI など、種類を問わず使える。

## このスキルで Claude がすること

| # | ステップ | ユーザーの出番 |
|---|---|---|
| 1 | インタビューで、作りたいものを聞き出して仕様を練る | 質問に答える |
| 2 | 画面のあるアプリは、題材から考えた方向性の違うデザイン案を 3 つ出す | 案を選ぶ |
| 3 | 仕様書（`SPEC.md`）に、完了の条件と確かめ方を書く | 承認する |
| 4 | リポジトリの準備（`CLAUDE.md`、Issue テンプレート、自動リリース）、作業前に既存のテストを通す | 署名鍵を登録する（Android、初回だけ。案内スクリプトをダブルクリック） |
| 5 | 実装計画（`docs/plans/`）：変えるファイル、作業ごとのテストと手順 | — |
| 6 | 実装：作業ごとに失敗するテストを先に書く | — |
| 7 | テスト・検証（自動テスト、Web は自動検査スクリプト、Android は画面の仕上げチェックリスト、エミュレーター、実機）と、経緯を知らないレビュー役によるコードレビュー | — |
| 8 | テスト結果・スクリーンショット・レビュー結果を見せる | OK を出す |
| 9 | 版番号を上げた PR をマージ → GitHub Actions がタグと Release を作る | — |
| 10 | 報告（やったこと／確かめた方法と結果／残っている問題） | — |

不具合修正は、Issue の起票 → その不具合で必ず失敗する確認の手段を作る → 原因 → 失敗するテストを先に書く → 修正、の順で進める。

誤字・文言・設定値の修正のような小さな変更は、インタビュー・デザイン案・仕様書・実装計画・コードレビューを省いた軽い手順（既存のテスト → 修正 → テスト → PR → 確認 → マージ）で進める。途中で変更が広がったら通常の手順に切り替える。

詳しい手順は [SKILL.md](SKILL.md) と `references/`（画面のデザイン、Web、Android、自動リリース、実装計画、手作業の案内）にある。

## インストール

### claude.ai（Claude Code のクラウドのセッションを含む）

1. [Releases](https://github.com/kotaooka/app-dev-workflow/releases/latest) から `app-dev-workflow-vX.Y.Z.skill` をダウンロードする
2. claude.ai の設定のスキルの画面からアップロードする

### Claude Code（手元の PC）

`.skill` は zip なので、`~/.claude/skills/` に展開する。

PowerShell：

```powershell
Expand-Archive -Path "$HOME\Downloads\app-dev-workflow-v1.0.0.skill" -DestinationPath "$HOME\.claude\skills" -Force
```

macOS・Linux：

```bash
unzip -o ~/Downloads/app-dev-workflow-v1.0.0.skill -d ~/.claude/skills
```

## Microsoft 365 Copilot Chat 版

職場の Microsoft 365 Copilot Chat で、Excel（数式・Power Query・VBA）、Python、HTML の Web ツールを作るための版（`m365/`）。Copilot は PC のファイルに直接触れないので、Copilot が出す PowerShell のコードを貼り付けて実行し、結果を貼り返してファイルを読み書きする。Git・GitHub・自動リリースは使わず、版番号と変更履歴とバックアップで管理する。個人の設定（profile）は入っていない。

1. [Releases](https://github.com/kotaooka/app-dev-workflow/releases/latest) から `app-dev-workflow-m365-vX.Y.Z.zip` をダウンロードする
2. Copilot Chat で **Agents** → **More agents** → **Add** の横の▼ → **Upload skill** を選び、ZIP をアップロードする

使えるのは Microsoft Copilot（Premium）の利用者だけ（Copilot Chat（Basic）では使えない）。手順と条件は Microsoft Learn の「Build skills for Microsoft 365 Copilot Chat」による（2026-12-01 時点）。

## 自分用の設定（profile.md）

コミットの作者、帰属表示、手元の PC のシェル、手持ちの端末、併用するスキルは、利用者ごとに違う。`profile.example.md` を `profile.md` という名前で複製して書き換え、スキルのフォルダに置く。無くても動くが、Claude が作業のたびに必要な項目を聞く。

claude.ai に入れる場合は、`profile.md` を含めた `.skill` を自分で作る。

```bash
cp profile.example.md profile.md
bash scripts/build_skill.sh dist/app-dev-workflow.skill --with-profile
```

`profile.md` は `.gitignore` に入っていて、このリポジトリには入らない。

## 呼び出し方

- 自動：「〜を作りたい」「〜する機能を追加して」「このバグを直して」「リリースして」などと頼むと読み込まれる
- 名前で：`/app-dev-workflow Fire TV で使うタイマーアプリを作りたい`

## 前提

- 返答・文書は日本語
- GitHub と `gh` CLI を使う。リリースは GitHub Actions
- Android の確認には Android SDK のエミュレーターと adb を使う

## ファイル構成

```
SKILL.md                 全体の流れと判断、既定の決めごと（詳細は references/ を必要なときに読む）
references/spec.md       インタビュー・デザイン案・仕様書
references/setup.md      リポジトリの準備・CLAUDE.md・作業前のテスト・Git の決まり
references/testing.md    テストを先に書く・検証の項目
references/review.md     コードレビュー・リリース前の確認・セキュリティの確認
references/debug.md      不具合修正の手順
references/stack.md      技術スタックの選び方
references/security.md   秘密情報・個人情報の漏れ、依存の脆弱性、GitHub の設定
profile.example.md       利用者の設定の記入例
references/web.md        Web ツール（レスポンシブ、ダーク／ライト、UI/UX、確かめ方）
references/android.md    Android（Fire TV 対応、データ移行、エミュレーター、実機、adb）
references/release.md    署名鍵の登録、CI とリリースの workflow、版番号
references/plan.md       実装計画の書き方とひな形
references/design.md     画面のデザイン（題材から決める、ありがちな見た目、書体、文言）
references/wizard.md     ユーザーの手作業を案内するスクリプトの作り方
assets/                  ひな形（CLAUDE.md、Issue テンプレート、.claude/settings.json）
assets/check-web.mjs     Web ツールの自動検査（Playwright）
assets/check-leaks.py    秘密情報・個人情報の漏れの検査
assets/workflows/        セキュリティの検査の workflow（gitleaks・OSV-Scanner）
assets/wizard/           署名鍵の作成と GitHub への登録の案内スクリプト（PowerShell）
m365/                    Microsoft 365 Copilot Chat 版の本文と専用の参考ファイル（共通の参考ファイルは作成時に同梱）
scripts/                 スキルの検査と .skill・M365 用 ZIP の作成（このリポジトリの CI 用）
```

## リリース

`SKILL.md` の `metadata.version` を上げた PR を main にマージすると、GitHub Actions が検査して、タグ `v<版番号>` と `.skill` 付きの Release を作る。版番号を上げない PR ではリリースされない。

## ライセンス

[MIT](LICENSE)
