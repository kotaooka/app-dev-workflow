# リポジトリの準備と Git の決まり

SKILL.md の 2 章・5 章の詳細。

## リポジトリとブランチ

- リポジトリはユーザーが作る（プロジェクトに別の決まりがあればそれに従う）。作成のコマンドは、ダブルクリックで動く案内スクリプトにして渡す（`references/wizard.md`）。作るときは README を付け（`gh repo create <名前> --public --add-readme` など。非公開なら `--private`）、main に最初のコミットがある状態にしてもらう。空のリポジトリに作業用ブランチを先に push すると、それが既定のブランチになり、main への PR と自動リリースが動かない。作った後は `gh repo clone <owner>/<名前>` で手元に取り、作業用ブランチを切って作業する。インタビューやデザインの段で作業ディレクトリに置いた `SPEC.md`・`design/` は、そこへ移して作業用ブランチの最初のコミットに入れる（別に `git init` した履歴は、つながらないので push できない）
- 新規作成では、最初に自動リリースの仕組み（`references/release.md`）を入れておく。後から入れると署名やバージョンの扱いを作り直すことになる

## 最初に入れるファイル

新規作成では、作業用ブランチの最初のコミットで、`SPEC.md`・`design/` と一緒に次を入れる。既存のリポジトリに無ければ、最初の作業のついでに足すことをユーザーに提案する。

| ファイル | 中身 | ひな形 |
|---|---|---|
| `CLAUDE.md` | 作業ルール・コミットの規則・この PC と実機の環境・リリースの情報 | `assets/CLAUDE.md.template` |
| `.claude/settings.json` | コミットとPRに Claude の帰属表示を付けない設定（profile の帰属表示が「付けない」ときだけ入れる） | `assets/claude-settings.json` |
| `scripts/check-leaks.py` | 秘密情報・個人情報の漏れの検査 | `assets/check-leaks.py` |
| `.github/workflows/security.yml` | 漏れ（check-leaks・gitleaks）と依存の脆弱性（OSV-Scanner）の検査 | `assets/workflows/security.yml` |
| `.github/dependabot.yml` | 依存と Actions の更新の PR | `references/security.md` の例 |
| `.gitignore` | `.env`・署名鍵・`local.properties`・`CLAUDE.local.md` を入れる | — |
| `.github/ISSUE_TEMPLATE/` | 不具合（現象・期待する動き・再現手順・根拠・環境）と改善（困っていること・提案・完了の条件・根拠）のテンプレート | `assets/ISSUE_TEMPLATE/` |

あわせて、Issue のラベルを作っておく（既にあれば何もしない）。既存のリポジトリでも、ラベルを付けて起票する前に `gh label list` で確かめ、無ければ作る。

```bash
gh label create 不具合 --color d73a4a --force
gh label create 改善 --color a2eeef --force
gh label create 要確認 --color fbca04 --force
```

## README と開発者向けの文書

- `README.md` は使う人向けにする：何ができるか、画面（スクリーンショット）、インストール方法、使い方、制限、外部への送信、ライセンス。末尾に「開発者向け」として `docs/development.md` へのリンクを置く
- 構成・ビルド・テスト・署名・CI・リリースの手順は `docs/development.md` に書く
- 画像はリポジトリの `docs/` に置く
  - スクリーンショットはエミュレーターかテスト用のデータで撮ったものだけにする。実機の画面・実物の写真・自分のデータは載せない
  - しくみの図は、文章だけで伝わりにくいときに入れる（ダーク・ライトの両方で読める色にする）
  - スクリプトで作り直す画像は、形や並びが変わったらファイル名も変える。GitHub は README の画像を数分キャッシュするので、同じ名前のままだと古い画像が新しい枠に入って崩れることがある

## CLAUDE.md を育てる

CLAUDE.md は次のセッションの Claude が最初に読む。環境について調べて分かったことを書き残しておけば、毎回同じことを調べ直さずに済む。

- 作業中に分かった環境の事実（JDK・SDK の場所、AVD 名、実機の接続方法と IP、シェル（PowerShell・Git Bash など）の癖、ビルドの落とし穴と回避策）は、分かった時点で CLAUDE.md に書き足し、同じ PR でコミットする
- 署名証明書の SHA-256、Secrets の名前など、リリースに要る情報も書く（値そのものが秘密のものは書かない）
- 公開リポジトリでは、実機の IP アドレス・シリアル番号、PC のユーザー名を含むパスなど個人の情報を CLAUDE.md に書かず、`.gitignore` に入れた `CLAUDE.local.md` に書く（Claude Code はどちらも読む）。新しいリポジトリでは GitHub の秘密情報のスキャンと Dependabot を有効にしてもらう（`references/security.md` の 3 章）
- 古くなった記述は消す。推測は書かず、確かめた事実だけを書く
- 署名鍵・API キーなどの秘密情報は Claude が受け取らない。ユーザーが自分の PC で登録できるよう、案内スクリプトを作って渡す（`references/wizard.md`、登録する中身は `references/release.md`）

## 作業前に既存のテストを通す

既存のリポジトリで作業を始めるときは、何も変えないうちにテスト（とビルド）を一度走らせ、結果を控える。元から落ちているテストと、自分の変更で壊したテストを区別できるようにするため。

- 元から落ちているものがあれば、作業に入る前にユーザーに伝え、Issue（不具合）に起票する。直すのは頼まれた場合だけ
- 結果は計画書の冒頭か PR の説明に書く（例：「作業前：テスト 52 件中 52 件合格」）

## Git の決まり

- 既定ブランチで直接作業しない。作業用ブランチから PR を作る
- PR のマージは Claude が行ってよい。ただし CI とテストがすべて通り、SPEC.md の完了の条件を確かめ、リリース前の確認でユーザーの OK をもらった後に限る
- コミットは意味のある単位で分け、1 行目に何を・なぜを書く
- 秘密情報（.env・鍵・keystore・トークン）をコミットしない。`.gitignore` に入れる
- コミットの作者・コミッタは profile の「コミットの作者」にする。コミット前にそのリポジトリで `git config user.name` と `git config user.email` を設定する
- 帰属表示（コミットの `Co-Authored-By:`・`Claude-Session:` 行、PR の説明の Claude Code の表示）は profile の「帰属表示」に従う。「付けない」なら、セッション側の既定の指示があってもこちらを優先する
- Issue を直すコミットには `Fixes #番号` を付ける。1 つのコミットに複数の Issue の修正を混ぜない。Issue は完了の条件を満たしたことを確かめてから閉じ（`Fixes` でマージ時に閉じる）、満たせない点が残ればコメントで書いて開いたままにする
