<div align="center">

<h1>app-dev-workflow</h1>

<p><b>「〜を作りたい」と言うだけで、Claude が聞き取りからリリースまでを、品質の確認つきで進めるための Agent Skill（Claude のスキル）。</b></p>

<p>
<a href="https://kotaooka.github.io/app-dev-workflow/"><b>紹介ページ</b></a> ·
<a href="#どこからでもすぐに"><b>入手する</b></a> ·
<a href="https://github.com/kotaooka/app-dev-workflow/releases/latest"><b>最新の Release</b></a>
</p>

<p>
<a href="https://github.com/kotaooka/app-dev-workflow/releases/latest"><img src="https://img.shields.io/github/v/release/kotaooka/app-dev-workflow?style=flat&color=D97757" alt="Release"></a>
<img src="https://img.shields.io/badge/Claude%20Code-plugin-D97757?style=flat" alt="Claude Code plugin">
<a href="LICENSE"><img src="https://img.shields.io/github/license/kotaooka/app-dev-workflow?style=flat&color=D97757" alt="License"></a>
</p>

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/hero-dark.svg">
  <img src="docs/images/hero-light.svg" alt="app-dev-workflow — 作りたい、と言うだけ。聞き取りから仕様、デザイン、テスト、レビュー、リリースまで、Claude がアプリ作りを最後まで進め、確かめた結果を残す Agent Skill" width="100%">
</picture>
</p>

</div>

あなたがするのは、質問に答える・案を選ぶ・承認する・OK を出す、の 4 つだけで、ほかは Claude が進める。Web・Android（スマホ・Fire TV）・デスクトップ・CLI など種類を問わず使え、職場向けに Microsoft 365 Copilot Chat 版もある。

> **In English:** An Agent Skill for Claude that takes an app from "I want to build X" to a tested, automatically released product: an interview, an approved spec, design options shown as real screenshots, test-first implementation, lint, checks for leaked secrets and vulnerable dependencies, settings that keep Claude from reading secret files, and CI releases. It covers web, Android (including Fire TV), desktop and CLI apps. The skill and everything it writes are in Japanese. Install in Claude Code with `/plugin marketplace add kotaooka/app-dev-workflow` and `/plugin install app-dev-workflow@app-dev-workflow`.

## 聞き取りからリリースまで。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.svg">
  <img src="docs/images/flow-light.svg" alt="工程の流れ：インタビューから自動リリースまで 10 工程と、利用者の承認・OK の 2 つの関門" width="100%">
</picture>

不具合の修正は、Issue の起票 → その不具合で必ず失敗する確かめ方を先に作る → 原因 → 失敗するテスト → 修正 → レビュー → 確認、の順で進める。

Claude Code では、互いに依存しない作業（デザイン案 3 つ、計画書で「並行可」とした実装の作業、検証、調べもの）をサブエージェントや裏で動くコマンドで同時に進める。判断と確かめは親の会話が持つ。claude.ai と M365 版では順に進める。

## 言葉ではなく、証拠を残す。

AI にアプリを頼むと、よく次のことが起きる。このスキルは、それぞれを手順と自動の検査で防ぐ。

| AI 任せで起きがちなこと | このスキルでは |
|---|---|
| 聞き返さずに作り始め、作り終えてから「そういう意味ではなかった」 | インタビューで目的・使う場面・正しさの基準を聞き、**仕様書の承認をもらうまで作らない** |
| 灰色の背景に青 1 色、同じ角丸カード…どこかで見た見た目 | 先に**機能と動線の案**（画面の並び・操作の手数）を見比べて決め、その上で題材から考えた**デザイン案 3 つ**（リッチ・標準・シンプルの表現の強さで分けるか、選んだ強さの中で方向性を変える）と書体・アイコンの案を、実物の画面と動きの録画で見せて選んでもらう |
| 「できました」と言うが動かしていない。期待値もコードと同じ計算 | **失敗するテストを先に書き**、期待値は規格の表・手計算など別の出典から。動かした結果つきで報告する |
| テストが通らないと、期待値を緩めたり、テストを消したり飛ばしたり、答えを埋め込んだりする | 不合格はそのまま報告。テストを書き換えて通すことを禁止し、直すなら理由を伝えて了承をもらう |
| 未使用の変数・未定義の名前・重複した定義が、気づかれずに混じる | **linter**（ruff・ESLint・Android Lint など）を最初から入れ、自分が書いたコードの指摘は重さに関わらず残さない |
| API キーや個人の情報を公開リポジトリに入れてしまう | **秘密情報・個人情報の漏れ**と**依存の脆弱性**を、手元と CI で自動検査。公開リポジトリでは CodeQL でコードも検査し、CI のアクションはコミットの SHA で固定する |
| AI が `.env` や署名鍵を読んで、会話や出力に出してしまう | `.env`・署名鍵・ホームの認証情報（`~/.ssh` など）を **Claude に読ませない設定**と、確認をすべて省くモードを使えなくする設定を、最初のコミットで入れる |
| 手作業でビルドして配り、版がばらばら | 版番号を上げた PR をマージすると、**署名つきの成果物を CI が自動でリリース**（署名鍵の取り違えも検査）。非公開リポジトリはタグの push でリリースし、Actions の枠を節約 |
| 小さな修正にも大げさな手続き | 誤字や設定値の修正、1 画面だけの小さな新規ツール、一度だけ使うスクリプトは、それぞれ軽い手順に切り替える（確かめる手順は省かない） |
| 業務のデータを公開リポジトリに入れてしまう | 業務のデータを扱うものは、既定でリポジトリを非公開にし、外部に送らない |

先に進む前に、それぞれの関門で止める。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/gates-dark.svg">
  <img src="docs/images/gates-light.svg" alt="品質の関門：仕様の承認、テスト先行、Lint、画面の検査、漏れの検査、脆弱性、レビュー、署名の照合" width="100%">
</picture>

## 案は、絵で選ぶ。

デザインの段で Claude が出す案の見本。題材は、チームで同時に編集できるかんばんの Web アプリ「Cadence」。**説明のために描いた見本で、実際に作ったアプリではない。**

題材の世界（壁の付箋・制御盤・会議室の板）から方向性の違う 3 案を考え、計画した書体を実際に読み込んで、PC とスマホの実寸の画面で描く。どの案にも同じ中身を入れて、違いが見た目だけになるようにしている。

- ほかの人のカーソルと、ドラッグ中のカード
- カードの詳細（チェックリスト、コメント、ほかの人が入力中の欄）
- 操作の通知、上限つきの列（作業中 3/3）、期限の近いカード
- スマホ：オフラインのあいだに変えた分を端末に残している表示

ダーク／ライトは閲覧者の設定で切り替わる。

**A 付箋の壁**：コルクの壁に貼った紙。丸い字（Zen Maru Gothic）、テープで留めた少し傾いた付箋、罫線のメモ帳の詳細、手書きの題（Klee One）

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/sample/kanban-a-dark.png"><img src="docs/images/sample/kanban-a-light.png" alt="デザイン案 A 付箋の壁：コルクの壁に、色の違う付箋をテープで貼ったかんばんと、同じ見た目のスマホの画面" width="100%"></picture>

**B 制御盤**：一覧を速く読む。カードの番号、状態の色の帯、作業中の列の上限のメーター、キーボードの操作（⌘K）。IBM Plex Sans JP と IBM Plex Mono

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/sample/kanban-b-dark.png"><img src="docs/images/sample/kanban-b-light.png" alt="デザイン案 B 制御盤：方眼の地に、番号と状態の色の帯で詰めて並べたかんばんと、スマホの画面" width="100%"></picture>

**C ホワイトボード**：会議室の板。アルミの枠とペン置き、マーカーの見出しと手書きの矢印（Yomogi）、磁石で留めた紙、終わったものは線で消す。ダークでは木の枠の黒板になる

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/sample/kanban-c-dark.png"><img src="docs/images/sample/kanban-c-light.png" alt="デザイン案 C ホワイトボード：枠とペン置きのある板に、磁石で紙を留めたかんばんと、スマホの画面" width="100%"></picture>

名前「Cadence」（チームのリズム）のロゴも、案ごとに考える。A は一段ずつ高くなる 3 枚の付箋、B は拍のように並ぶ 4 本のバー（最後の 1 本だけ色）、C はマーカーで書いた「C」の開いたところから ✓ が抜ける形。明るい地・暗い地、アプリのアイコン、ファビコンの大きさ（32・16 px）で崩れないかを並べて確かめる。

<img src="docs/images/sample/logos.png" alt="ロゴ案 3 つ：明るい地と暗い地のワードマーク、アプリのアイコン、32 px と 16 px" width="100%">

アイコン案も 3 つ出し、大きい表示・ホーム画面の実寸（48 px）・モノクロ版を、明るい壁紙と暗い壁紙で並べて比べる。見本を描いた段階で、A と B の地の色が暗い壁紙に沈んで見えなくなることが分かり、地を明るくした。

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/sample/icons-dark.png"><img src="docs/images/sample/icons-light.png" alt="アイコン案 3 つの比較：大きい表示、ホーム画面の 48 px、モノクロ版" width="100%"></picture>

見本の元の HTML は `docs/sample/`、画像は `node scripts/render_sample.mjs`（Playwright が要る）で作る。紹介ページに載せる WebP は、そのあと `python scripts/site_samples.py`（Pillow が要る）で作る。

## 中身は、つながっている。

スキルが扱うもの（仕様書・計画書・PR・Issue など）と、その関係。[紹介ページ](https://kotaooka.github.io/app-dev-workflow/#map)では、箱を選ぶとつながりと、それを受け持つファイルが出る。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/er-dark.svg">
  <img src="docs/images/er-light.svg" alt="中身のつながり：作業・動線の案・デザイン案・アイコン案・仕様書・完了の条件・計画書・作業の単位・テスト・コミット・Issue・PR・検査結果・Release・用語集・判断の記録がリポジトリの中でつながり、利用者の設定が作業に既定の値を渡す。案を選ぶ・仕様書を承認する・PR に OK を出すのがあなたの出番" width="100%">
</picture>

`SKILL.md`（約 220 行）には流れと判断だけを書き、詳しい手順は必要になった段で 15 本の参考ファイルを読む（読み込むたびに文脈を食わないように）。検査のスクリプト、CI の workflow、ひな形、案内スクリプトは `assets/` にあり、そのまま各プロジェクトに複製して使う。README の図は `scripts/make_diagrams.py` で作り、色・組み・書体（M PLUS 1 と Geist Mono を、使う文字だけに絞って埋め込む）を紹介ページ（`site/`）にそろえる。上の関係図は `site/assets/er.json` から作り、紹介ページの動く関係図も同じデータを読む。

取り入れた考え方：

| 出典 | 取り入れたもの |
|---|---|
| obra/superpowers | 実装計画、テストを先に書く、経緯を知らないレビュー役、作業前に既存のテストを通す |
| anthropics frontend-design | 題材から決めるデザイン、ありがちな見た目の一覧、画面の文言 |
| mattpocock/skills | テストの質（期待値は別の出典）、再現手段を先に作るデバッグ、手作業の案内スクリプト、縦の作業分け、用語集と判断の記録、作りの見直し（入口の小さな部品・消してみる）、取り消しにくい git の操作を止めるフック |
| taste-skill | 画面の自動検査、表示の速さの基準 |
| ui-ux-pro-max | アプリ画面の仕上げチェックリスト、Jetpack Compose の決まり、使い勝手の点検（入力欄・戻る・取り消しにくい操作・グラフ） |
| impeccable | 崩れにくさの確認、Material 3、既存の画面を磨く手順と直す順番、画面の目的（操作する・読む・見せる）ごとの飾りの置き場所 |
| LottieFiles motion-design | 動きの時間と曲線の決まり |
| cloudflare security-audit | リリース前のセキュリティの確認 |
| デジタル庁 AI 駆動開発実践ガイドブック | 秘密情報のファイルを AI に読ませない設定、Lint、テストを書き換えて通さない、CI のアクションを SHA で固定、仕様書の完了の条件に例外のときの動き |
| 実際の使用 | 公開アプリの既定値を個人に寄せない、アイコン、実際の書体で描く、シリアル番号の検出 |

## どこからでも、すぐに。

### claude.ai（Claude Code のクラウドのセッションを含む）

1. [Releases](https://github.com/kotaooka/app-dev-workflow/releases/latest) から `app-dev-workflow-vX.Y.Z.skill` をダウンロードする
2. claude.ai の設定のスキルの画面からアップロードする

### Claude Code（手元の PC）

プラグインとして入れるのがいちばん手軽で、更新も `/plugin` の画面からできる。Claude Code で次を実行する。

```
/plugin marketplace add kotaooka/app-dev-workflow
/plugin install app-dev-workflow@app-dev-workflow
```

新しい Claude Code（2.1.275 以降）なら、次の 1 行でもよい。

```
/plugin install app-dev-workflow --marketplace kotaooka/app-dev-workflow
```

プラグインを使わずに入れるなら、`.skill` は zip なので `~/.claude/skills/` に展開する。

PowerShell：

```powershell
Expand-Archive -Path "$HOME\Downloads\app-dev-workflow-v1.0.0.skill" -DestinationPath "$HOME\.claude\skills" -Force
```

macOS・Linux：

```bash
unzip -o ~/Downloads/app-dev-workflow-v1.0.0.skill -d ~/.claude/skills
```

### Microsoft 365 Copilot Chat

職場の Microsoft 365 Copilot Chat で、Excel（数式・Power Query・VBA）、Python、HTML の Web ツールを作るための版（`m365/`）。Copilot は PC のファイルに直接触れないので、Copilot が出す PowerShell のコードを貼り付けて実行し、結果を貼り返してファイルを読み書きする（チャットに添付したファイルは Copilot がそのまま読む）。Git・GitHub・自動リリースは使わず、版番号と変更履歴とバックアップで管理する。個人の設定（profile）は入っていない。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/m365-dark.svg">
  <img src="docs/images/m365-light.svg" alt="Microsoft 365 Copilot Chat 版：Copilot・利用者・PC のフォルダの間で PowerShell を介して読み書きする 7 段のやり取り" width="100%">
</picture>

最初に、作業するフォルダで PowerShell を開き、環境（PowerShell の版、制約付き言語モード、Excel の自動操作、Python の有無）を確かめるコードを実行してもらい、職場の制限に合わせて方法を選ぶ。

1. [Releases](https://github.com/kotaooka/app-dev-workflow/releases/latest) から `app-dev-workflow-m365-vX.Y.Z.zip` をダウンロードする
2. Microsoft 365 Copilot で **Plugins** → **Add** → **Upload** を選び、ZIP をアップロードする

使えるのは Microsoft Copilot（Premium）の利用者だけ（Copilot Chat（Basic）では使えない）。手順と条件は Microsoft Learn の「Build skills for Microsoft 365 Copilot Chat」による（2026-12-18 時点）。

### 自分用の設定（profile.md）

コミットの作者、帰属表示、手元の PC のシェル、手持ちの端末、併用するスキルは、利用者ごとに違う。`profile.example.md` を `profile.md` という名前で複製して書き換え、スキルのフォルダに置く。プラグインとして入れた場合は、更新で消えないよう `~/.claude/app-dev-workflow-profile.md` という名前で置く。無くても動くが、Claude が作業のたびに必要な項目を聞く。

claude.ai に入れる場合は、`profile.md` を含めた `.skill` を自分で作る。

```bash
cp profile.example.md profile.md
bash scripts/build_skill.sh dist/app-dev-workflow.skill --with-profile
```

`profile.md` は `.gitignore` に入っていて、このリポジトリには入らない。`zip` コマンドが無い環境（Windows の Git Bash など）では、代わりに Python で `.skill` を作る。

### 呼び出し方

- 自動：「〜を作りたい」「〜する機能を追加して」「このバグを直して」「リリースして」などと頼むと読み込まれる
- 名前で：`/app-dev-workflow Fire TV で使うタイマーアプリを作りたい`

### 前提

- 返答・文書は日本語
- GitHub と `gh` CLI を使う。リリースは GitHub Actions
- Android の確認には Android SDK のエミュレーターと adb を使う

## 開発者向け

### このスキルを直す人（手元の PC）

展開して入れると、リポジトリを直しても手元のスキルは古いままになり、どちらが新しいか分からなくなる。直す人は、スキルのフォルダをリポジトリへのリンクにする。`profile.md` はリポジトリの直下に置く（`.gitignore` 済み）。

```powershell
New-Item -ItemType Junction -Path "$HOME\.claude\skills\app-dev-workflow" -Target "<リポジトリの場所>"
```

```bash
ln -s "<リポジトリの場所>" ~/.claude/skills/app-dev-workflow
```

リンクにすると、リポジトリで切り替えているブランチの内容がそのまま使われる。作業用ブランチの変更を試せる代わりに、試しの途中の内容も使われる。claude.ai の分はリンクできないので、Release のたびに入れ替える。

### ファイル構成

```
SKILL.md                 全体の流れと判断、既定の決めごと（詳細は references/ を必要なときに読む）
references/spec.md       インタビュー・機能と動線の案・デザイン案と書体・仕様書
references/setup.md      リポジトリの準備・秘密情報を読ませない設定・README の形・CLAUDE.md・作業前のテスト・Git の決まり
references/testing.md    テストを先に書く・検証の項目・Lint・揺れないテスト・Windows の文字コード・要確認の Issue
references/review.md     コードレビュー・リリース前の確認・セキュリティの確認
references/debug.md      不具合修正の手順
references/stack.md      技術スタックの選び方
references/security.md   秘密情報・個人情報の漏れ、依存の脆弱性、CodeQL、GitHub の設定
profile.example.md       利用者の設定の記入例
references/web.md        Web ツール（レスポンシブ、ダーク／ライト、UI/UX、確かめ方）
references/android.md    Android（Fire TV 対応、データ移行、エミュレーター、実機、adb、R8 での縮小と軽さの測り方）
references/desktop-cli.md デスクトップアプリ・コマンドライン（入出力の決まり、ウィンドウ、データの置き場、配布）
references/release.md    署名鍵の登録、CI とリリースの workflow（公開はマージ・非公開はタグ）、CI を軽くする工夫、版番号
references/plan.md       実装計画の書き方とひな形、作りの見直し（リファクタリング）
references/design.md     画面のデザイン（題材から決める、ありがちな見た目、書体、文言、既存の画面を磨く、使い勝手の点検）
references/wizard.md     ユーザーの手作業を案内するスクリプトの作り方
references/parallel.md   サブエージェントに作業を任せるときの決まり
assets/                  ひな形（CLAUDE.md、Issue テンプレート、秘密情報を読ませない .claude/settings.json と git の操作を止めるフック）
assets/check-web.mjs     Web ツールの自動検査（Playwright）
assets/check-leaks.py    秘密情報・個人情報の漏れの検査
assets/workflows/        セキュリティの検査の workflow（gitleaks・OSV-Scanner）
assets/wizard/           署名鍵の作成と GitHub への登録の案内スクリプト（PowerShell）
m365/                    Microsoft 365 Copilot Chat 版の本文と専用の参考ファイル（共通の参考ファイルは作成時に M365 向けに書き換えて同梱。`scripts/m365_refs.py`）
scripts/                 スキルの検査、.skill・M365 用 ZIP の作成（CI 用）、図・見本・紹介ページの作成
tests/                   漏れの検査、git の操作を止めるフック、ひな形の設定（deny・Actions の SHA 固定）のテスト（スキルには入れない）
eslint.config.mjs        このリポジトリの JavaScript の Lint の設定（CI で ruff・ShellCheck・PSScriptAnalyzer と一緒に走らせる）
docs/                    README の図と、デザイン案の見本（docs/sample/）
site/                    紹介ページ（GitHub Pages）
```

### リリース

`SKILL.md` の `metadata.version` を上げた PR を main にマージすると（`.claude-plugin/plugin.json` の `version` と `m365/SKILL.md` の版も同じ番号に上げる。食い違うと検査で落ちる）、GitHub Actions が検査して、タグ `v<版番号>` と、`.skill`・M365 版の ZIP 付きの Release を作る。版番号を上げない PR ではリリースされない。

## ライセンス

[MIT](LICENSE)

README の図（`docs/images/`）と紹介ページには、書体 M PLUS 1・Geist・Geist Mono を使う文字だけに絞って埋め込んでいる。どれも SIL Open Font License 1.1（`site/fonts/OFL-*.txt`）。
