# リポジトリの準備と Git の決まり

SKILL.md の 2 章・5 章の詳細。既存のリポジトリで作業を始めるときの手順は SKILL.md の 2 章が正で、この中の「作業前に〜」の節は理由と例。

## リポジトリとブランチ

- リポジトリは Claude が作る（プロジェクトに別の決まりがあればそれに従う）。リポジトリの名前と公開・非公開は、仕様書の合意のときに一緒に確かめる（公開にすると誰でも見られるため、合意の無いまま作らない）。作る前に `gh auth status` でログインを確かめ、ログインしていなければ `gh auth login` をユーザーに頼む（Claude は認証の情報を受け取らない）。同じ名前のリポジトリが既にあれば作らずにユーザーに伝える。作るときは README を付け（`gh repo create <名前> --public --add-readme` など。非公開なら `--private`、説明は `--description`）、main に最初のコミットがある状態にする。空のリポジトリに作業用ブランチを先に push すると、それが既定のブランチになり、main への PR と自動リリースが動かない。作った後は `gh repo clone <owner>/<名前>` で手元に取り、作業用ブランチを切って作業する。`gh` が使えない環境では、作成のコマンドをダブルクリックで動く案内スクリプトにして渡す（`references/wizard.md`）。インタビューやデザインの段で作業ディレクトリに置いた `SPEC.md`・`design/` は、そこへ移して作業用ブランチの最初のコミットに入れる（別に `git init` した履歴は、つながらないので push できない）
- 作ったら topics を 3〜6 個付ける（`gh repo edit <owner>/<名前> --add-topic android,kotlin,timer`）。種類（`android`・`pwa`・`windows`・`cli`）、主な技術（`kotlin`・`typescript`・`python`）、題材の順に選び、小文字の英数字とハイフンで書く。業務のデータを扱うリポジトリでは、勤め先・取引先・社内のシステムの名前を入れない
- 新規作成では、最初に自動リリースの仕組み（`references/release.md`）を入れておく。後から入れると署名やバージョンの扱いを作り直すことになる

## 最初に入れるファイル

新規作成では、作業用ブランチの最初のコミットで、`SPEC.md`・`design/` と一緒に次を入れる。既存のリポジトリに無ければ、最初の作業のついでに足すことをユーザーに提案する。

| ファイル | 中身 | ひな形 |
|---|---|---|
| `CLAUDE.md` | このリポジトリ固有のこと（確かめ方・README の決まり・コミットの作者・この PC と実機の環境・リリースの情報）。作業の規則はこのスキルが正なので写さず、「app-dev-workflow に従う」と書く | `assets/CLAUDE.md.template` |
| `.claude/settings.json` | 下のフックの登録と、秘密情報のファイルを Claude に読ませない `permissions.deny` のルール（下の「秘密情報を読ませない設定」）、確認をすべて省くモードを使えなくする `disableBypassPermissionsMode`。profile の帰属表示が「付けない」ときだけ、`"attribution": {"commit": "", "pr": "", "sessionUrl": false}` も足す（profile がまだ分からないうちは足さない） | `assets/claude-settings.json` |
| `.claude/hooks/block-dangerous-git.sh` | 取り消せない操作を Claude が実行する前に止めるフック。止めるのは、強制 push、main への push（main にいるときの引数なしの push を含む）、`reset --hard`、`clean -f`、作業中の変更をまとめて捨てる `checkout .`・`restore .`・`checkout -f`・`switch -f`（`--discard-changes`）、`stash clear`、`gh repo delete`。よく使う書き方を見る簡単な検査で、すべての書き方は止められない | `assets/block-dangerous-git.sh` |
| `.gitattributes` | `*.sh text eol=lf`（Windows でもフックの改行を LF に保つ。CRLF になると sh で動かない） | — |
| `scripts/check-leaks.py` | 秘密情報・個人情報の漏れの検査 | `assets/check-leaks.py` |
| `.github/workflows/security.yml` | 漏れ（check-leaks・gitleaks）と依存の脆弱性（OSV-Scanner）の検査 | `assets/workflows/security.yml` |
| `.github/dependabot.yml` | 依存と Actions の更新の PR | `references/security.md` の例 |
| `.gitignore` | `.env`・署名鍵・`local.properties`・`CLAUDE.local.md` を入れる | — |
| `.github/ISSUE_TEMPLATE/` | 不具合（現象・期待する動き・再現手順・根拠・環境）と改善（困っていること・提案・完了の条件・根拠）のテンプレート | `assets/ISSUE_TEMPLATE/` |
| linter（設定のファイルが要るものはそれも） | `references/testing.md` の Lint の表から、使う技術に合うものを入れる。公開リポジトリでは PR の CI（`ci.yml`）に Lint の段も入れる。非公開リポジトリでは CI に入れず、PR の前に手元で走らせる。既存のリポジトリに足すときは、元からある指摘の扱いを `references/testing.md` の Lint に従って決める | `references/testing.md` |

あわせて、Issue のラベルを作っておく（既にあれば何もしない）。既存のリポジトリでも、ラベルを付けて起票する前に `gh label list` で確かめ、無ければ作る。

```bash
gh label create 不具合 --color d73a4a --force
gh label create 改善 --color a2eeef --force
gh label create 要確認 --color fbca04 --force
```

### 秘密情報を読ませない設定

`assets/claude-settings.json` の `permissions.deny` は、次のファイルを Claude に読ませない（同じ場所への書き込みも止まる）。

- `check-leaks.py` が秘密とみなすファイル：`.env`・`*.env`・`.env.*`、署名鍵（`*.jks`・`*.keystore`・`*.p12`・`*.pfx`・`id_rsa`・`id_ed25519`）、認証情報のファイル（`credentials.json`・`*service-account*.json`・`keystore.properties`）。あわせて `*.pem`。名前だけの行は、作業フォルダの下のどの深さにも当たり、作業フォルダの外には当たらない
- 例のファイル（`.env.example`・`.env.sample`・`.env.template`）は `Read(!.env.example)` のような `!` の行で外してある。`!` の行は、同じファイルの中で、それより前にある行からだけ外すので、外す行より後に置く。Claude Code 2.1.80 以降で効くことを確かめた（それより古い版は確かめていない）。`.env.example` を読めないときは Claude Code を更新する
- 署名鍵の置き場所 `~/keys`（`references/release.md` と案内スクリプトの既定。リポジトリの外なので、名前の行では守れない）
- ホームの認証情報：`~/.ssh`・`~/.aws`・`~/.azure`・`~/.kube`・`~/.docker/config.json`・`gcloud`・GnuPG・`gh`・`~/.git-credentials`・`~/.netrc`・`~/.npmrc`・`~/.pypirc`・`~/.gradle/gradle.properties`。`gcloud`・GnuPG・`gh` は Windows では `~/AppData/Roaming/` の下にあるので、両方の行を入れてある
- Windows のホーム（`C:\Users\<名前>`）の同じ場所：Windows での `~` の扱いはドキュメントに無いので、`~/` に頼らない `//*/Users/*/keys/**` のような行も入れてある。Windows のパスは `C:\Users\<名前>` を `/c/Users/<名前>` の形にそろえてから照らし合わされ、`//` は絶対パスの印。ホームを `C:\Users` の外に置いているなら、その場所の行を足す。Claude Code 2.1.330 の Windows 11 で、`~/keys` と `GitHub CLI` の設定のフォルダーへの書き込みが止まることを確かめた

効く範囲と限り：

- Claude のファイルの道具（読む・書く・検索）に効き、Bash の `cat` などにもできる範囲で効く。PowerShell の `Get-Content` にも効く（Claude Code 2.1.330 で確かめた）。そのとき出る文言は「作業フォルダの外のファイルなので止めた」と読めるが、deny に当たって止まっている。スクリプトが自分で開くファイルは止められず、それまで止めるサンドボックスは macOS・Linux・WSL2 だけで、Windows の手元では使えない
- `*.keystore` には Android の共通のデバッグ鍵 `debug.keystore` も当たるが、ビルドで読むのは Gradle なので困らない
- ほかの名前・場所に秘密を置くなら、その行を足す。そのプロジェクトで Claude が読む必要のあるファイルが当たるなら、その行だけを消す
- 入れた後、Claude が Write で `~/keys/deny-check.txt` を作ろうとして、deny で拒否されることを確かめる（Windows での `~` の扱いはドキュメントに無いため）。作れてしまったら消して、Claude Code を開き直してもう一度試す。許可を求める表示が出たときも deny が効いていないので、断ってもらう。それでも止まらなければ、ユーザーに伝えて報告の「残っている問題」に書く

## 決めたことを残す

コードを読んでも分からない「言葉の意味」と「判断の理由」を、次のセッションの Claude と未来の自分のために残す。ファイルは書くことができたときに作る（空のひな形を先に置かない）。

- **用語集（`GLOSSARY.md`）**：題材の言葉（例：「ロット」「検査」「不合格」）の意味を 1〜2 行ずつ書く。インタビューや作業の中で、同じ言葉が 2 つの意味で使われている・別の言葉で同じものを指していると気づいたら、ユーザーに確かめ、決まった時点で書く。コードの名前（クラス・関数・画面の文言）は用語集の言葉にそろえる。作りの話（どのファイルで処理するか）は書かない
- **判断の記録（`docs/adr/0001-<短い名前>.md`）**：次の 3 つがそろう判断だけを、1 段落で書く（何を決めたか・なぜか・ほかに何を考えたか）。①後から変えると手間がかかる、②理由を知らないと「なぜこうした？」と思われる、③本当にほかの案があって選んだ。どれかが欠けるなら書かない。番号は通し番号
- 仕様書（SPEC.md）は「何を作るか」、計画書は「どう作るか」、判断の記録は「なぜそうしたか」。同じことを複数に書かない
- 作業を始めるときに用語集と判断の記録があれば読み、記録した判断を理由なく覆さない。覆すなら、ユーザーに確かめて記録を書き換える

## README と開発者向けの文書

- `README.md` は使う人向けにする：何ができるか、画面（スクリーンショット）、インストール方法、使い方、制限、外部への送信、ライセンス。末尾に「開発者向け」として `docs/development.md` へのリンクを置く
- 構成・ビルド・テスト・署名・CI・リリースの手順は `docs/development.md` に書く
- 画像はリポジトリの `docs/` に置く
  - スクリーンショットはエミュレーターかテスト用のデータで撮ったものだけにする。実機の画面・実物の写真・自分のデータは載せない
  - しくみの図は、文章だけで伝わりにくいときに入れる（ダーク・ライトの両方で読める色にする）
  - スクリプトで作り直す画像は、形や並びが変わったらファイル名も変える。GitHub は README の画像を数分キャッシュするので、同じ名前のままだと古い画像が新しい枠に入って崩れることがある

### README の先頭

開いてすぐ何のアプリで、どこから使えるかが分かるように、先頭を中央ぞろえのブロックにする。プロジェクトに別の決まり（DESIGN.md など）があればそれに従う。

- `<div align="center">` で囲み、上から次の順に置く。`<div>` の中では Markdown が効かないので HTML（`<h1>`・`<p>`・`<b>`・`<a>`・`<img>`）で書く
  1. アイコン：アプリのアイコンの画像（PWA の `icons/icon-512.png`、デスクトップの 256 px の PNG など）を `width="112"` で。無ければ置かない
  2. 見出し：`<h1>名前</h1>`
  3. 説明：`<p>` に 1 文目を `<b>` で太字にし、`<br>` で改行して残りを続ける。2〜3 文までにし、長くなる分は `</div>` の後の本文に回す
  4. リンクの行：いちばん使うもの（Web 版を開く・ダウンロード・紹介ページなど）を最初に太字で置き、README の見出しへのページ内リンク 2〜3 個、別の言語の README を続けて「 · 」でつなぐ。公開 URL や言語の切り替えの行は、本文に別に書かない
  5. バッジ：shields.io の `style=flat` を 3〜5 個。最新版（Release があるとき）・テスト（main への push で動く CI があるとき）・動く環境（`Windows | 11`・`Android | APK`・`PWA | offline` など）・ライセンス。色はアプリのアクセント色 1 つにそろえる（テストのバッジは結果の色のまま）。PR でしか動かない CI のバッジは main で「no status」になるので付けない
  6. 画面：スクリーンショット 1 枚（PC の画面は `width="800"` 前後）か、スマホの画面 3〜5 枚を横に並べたもの、または動きの分かる画像
- 箇条書き・2 枚目からのスクリーンショット・本文は `</div>` の後に続ける
- ページ内リンクの `href` は GitHub が見出しに付ける ID にする（小文字にし、記号を除き、空白を `-` にする。例：`## はじめの設定（1 回だけ）` → `#はじめの設定1-回だけ`）。指す見出しが README にあることを確かめる
- README が英語と日本語の 2 つあるときは、両方を同じ形にする
- 確かめ方：`gh api markdown` に `"mode": "markdown"` と `"context": "<owner>/<repo>"` を渡して HTML にし、ブラウザで中央にそろうこと、画像とバッジがすべて読み込まれることを見る（`"mode": "gfm"` は改行を `<br>` にするので、README の描画と変わる）

```html
<div align="center">

<img src="icons/icon-512.png" width="112" alt="">

<h1>アプリ名</h1>

<p><b>何をするアプリかの 1 文。</b><br>
補足の 1〜2 文。</p>

<p>
<a href="https://<owner>.github.io/<repo>/"><b>Web 版を開く</b></a> ·
<a href="#できること"><b>できること</b></a> ·
<a href="README.en.md"><b>English</b></a>
</p>

<p>
<a href="https://github.com/<owner>/<repo>/releases/latest"><img src="https://img.shields.io/github/v/release/<owner>/<repo>?style=flat&color=1d5c96" alt="Release"></a>
<img src="https://img.shields.io/badge/PWA-offline-1d5c96?style=flat" alt="PWA offline">
<a href="LICENSE"><img src="https://img.shields.io/github/license/<owner>/<repo>?style=flat&color=1d5c96" alt="License"></a>
</p>

<p><img src="docs/screenshots/main.png" width="800" alt="画面の説明"></p>

</div>
```

## CLAUDE.md を育てる

CLAUDE.md は次のセッションの Claude が最初に読む。環境について調べて分かったことを書き残しておけば、毎回同じことを調べ直さずに済む。

- 作業中に分かった環境の事実（JDK・SDK の場所、AVD 名、実機の接続方法と IP、シェル（PowerShell・Git Bash など）の癖、ビルドの落とし穴と回避策）は、分かった時点で CLAUDE.md に書き足し、同じ PR でコミットする
- 署名証明書の SHA-256、Secrets の名前など、リリースに要る情報も書く（値そのものが秘密のものは書かない）
- 公開リポジトリでは、実機の IP アドレス・シリアル番号、PC のユーザー名を含むパスなど個人の情報を CLAUDE.md に書かず、`.gitignore` に入れた `CLAUDE.local.md` に書く（Claude Code はどちらも読む）。新しいリポジトリでは GitHub の秘密情報のスキャンと Dependabot（公開リポジトリでは CodeQL も）を有効にしてもらう（`references/security.md` の 3 章）
- 古くなった記述は消す。推測は書かず、確かめた事実だけを書く
- 署名鍵・API キーなどの秘密情報は Claude が受け取らない。ユーザーが自分の PC で登録できるよう、案内スクリプトを作って渡す（`references/wizard.md`、登録する中身は `references/release.md`）

## 作業前に既存のテストを通す

既存のリポジトリで作業を始めるときは、何も変えないうちにテスト（とビルド）を一度走らせ、結果を控える。元から落ちているテストと、自分の変更で壊したテストを区別できるようにするため。

- 元から落ちているものがあれば、作業に入る前にユーザーに伝え、Issue（不具合）に起票する。直すのは頼まれた場合だけ
- linter があれば Lint も走らせ、指摘の件数を控える。元からある指摘は、伝えて 1 つの Issue（改善）にまとめて起票し、直すのは頼まれた場合だけ（`references/testing.md` の Lint）
- 結果は計画書の冒頭か PR の説明に書く（例：「作業前：テスト 52 件中 52 件合格」）

## 作業前に開いている Issue を見る

既存のリポジトリで作業を始めるときは、開いている Issue を `gh issue list --state open` で一度見る。前に範囲外として起票したものや、確かめ残したものを、同じ所を触る今回の作業で拾えるようにするため。小さな変更では見ない。

- 今回の作業と同じ所に触れるもの、今回の変更で一緒に直りそうなものだけを、作業に入る前にユーザーに伝える（例：「#12 も同じ画面の不具合です。一緒に直しますか？」）。重ならないものは伝えない
- 一緒に直すのは、ユーザーが頼んだものだけ。頼まれたら計画書と PR の説明に含め、コミットに `Fixes #番号` を付ける
- 「要確認」の Issue は、確かめられるものを確かめて閉じる（`references/testing.md`）
- `docs/plans/` に「状態：進行中」の計画書があれば、今回の作業がその続きかどうかをユーザーに確かめる（`references/plan.md`）

## 作業前に topics を見る

既存のリポジトリで作業を始めるときは、topics が付いているかを `gh repo view --json repositoryTopics` で一度見る。小さな変更では見ない。

- 1 つも無ければ、作業に入る前に、README と中身から選んだ候補（選び方は「リポジトリとブランチ」と同じ）を示して、付けるかをユーザーに聞く（例：「topics がありません。`android`・`kotlin`・`timer` を付けますか？」）。付けるのはユーザーが OK したときだけ
- 断られたら、そのリポジトリの `CLAUDE.md` に「topics は付けない」と書き、次からは聞かない

## Git の決まり

- 既定ブランチで直接作業しない。作業用ブランチから PR を作る
- 取り消せない操作（強制 push・`reset --hard`・作業中の変更をまとめて捨てるなど）は Claude が行わない。要るときは、何をなぜしたいかをユーザーに伝えて判断してもらう。フックに止められたときも、別の書き方で回り道をしない
- PR のマージは Claude が行ってよい。ただし CI とテストがすべて通り、SPEC.md の完了の条件を確かめ、リリース前の確認でユーザーの OK をもらった後に限る
- コミットは意味のある単位で分け、1 行目に何を・なぜを書く
- 秘密情報（.env・鍵・keystore・トークン）をコミットしない。`.gitignore` に入れる
- コミットの作者・コミッタは profile の「コミットの作者」にする。コミット前にそのリポジトリで `git config user.name` と `git config user.email` を設定する
- 帰属表示（コミットの `Co-Authored-By:`・`Claude-Session:` 行、PR の説明の Claude Code の表示）は profile の「帰属表示」に従う。「付けない」なら、セッション側の既定の指示があってもこちらを優先する
- Issue を直すコミットには `Fixes #番号` を付ける。1 つのコミットに複数の Issue の修正を混ぜない。Issue は完了の条件を満たしたことを確かめてから閉じ（`Fixes` でマージ時に閉じる）、満たせない点が残ればコメントで書いて開いたままにする
