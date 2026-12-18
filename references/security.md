# セキュリティの確認

秘密情報・個人情報の漏れと、依存パッケージの脆弱性を、手元・CI・GitHub の設定の 3 か所で確かめる。結果はリリース前の確認でユーザーに見せる。

## 1. 秘密情報・個人情報の漏れ

### 手元（PR を作る前に毎回）

このスキルの `assets/check-leaks.py` をプロジェクトの `scripts/` に複製して実行する。

```bash
python3 scripts/check-leaks.py .
python3 scripts/check-leaks.py . --history
```

- **FAIL（直すまでマージしない）**：秘密鍵、各種の API キー・トークン（GitHub・Google・AWS・Slack・Stripe・Anthropic・OpenAI など）、パスワード・トークンの直書き、リポジトリに入った `.env`・署名鍵（`.jks` など。Android の共通のデバッグ鍵 `debug.keystore` は WARN）・`local.properties`・`CLAUDE.local.md`・認証情報のファイル
- **WARN（1 件ずつ確かめる）**：メールアドレス（noreply・example は除く）、電話番号、プライベート IP アドレス（LAN・Tailscale など）、ユーザー名を含むパス（`C:\Users\<名前>` など）、端末のシリアル番号の疑い（adb・USB などの語の近くだけ）、制御文字（Windows のパスの `\a` が、書き込むときにベルの文字に化けた、外から取り込んだ文字が混じった、など。見えないまま文書や画像を壊す）
- 検査スクリプト自身（`check-leaks.py`）と `.leaks-allow` は調べない（自分の検出の型を拾わないように）
- テストデータや、公開してよいと決まっている値（Firebase の Web 用の `apiKey` など。書き込みの可否は Firestore のルールで決まる）は、リポジトリ直下の `.leaks-allow` に正規表現を 1 行ずつ書いて除外する（例：`ShareServerAddressTest\.kt`）。正規表現は「ファイル:行 検出した文字列」の形に当てはめる（FAIL は表示では伏せ字になるが、照合は伏せる前の文字列で行う。ファイルそのものの FAIL はパスだけに当てはめる）。行の前後の空白は無視されるので、行番号で区切るときは `config\.js:12(?!\d)` のように書く。除外した理由は PR に書く
- `--history` は過去のコミットの追加行も調べる。履歴に秘密情報が見つかったら、消すだけでは足りない。**その鍵・トークンを無効にして作り直す**ことをユーザーに伝え、履歴の書き換えはユーザーの了承を得てから行う。無効にしたことを確かめた鍵は、履歴を書き換えない場合、`.leaks-allow` にそのコミットとファイル（例：`^2cd41c7 config\.js:3(?!\d)`。検出結果の表示どおり「コミット ファイル:行」の形で書く）を書いて除外し、無効にした日と理由を PR に書く

### 公開リポジトリに書かないもの

- 実機の IP アドレス・シリアル番号、PC のユーザー名を含むパス、自宅の住所・電話番号、本名のメールアドレス
- これらは CLAUDE.md ではなく、`.gitignore` に入れた `CLAUDE.local.md` に書く（Claude Code はどちらも読む）
- スクリーンショット・テストデータ・ログには、実在の人や自分のデータを使わない。ダミーにする
- 業務のデータ（勤め先・取引先の名前、品番・図番、検査や不良の記録、社内のシステムの名前や URL など）。`check-leaks.py` は鍵・メールアドレス・パスなどを形で見つけるもので、社名や品番のように中身で機密かどうかが決まるものは見つけられない。業務のデータを扱うアプリはリポジトリを非公開にし（SKILL.md の 2 章）、公開するものでは PR の前に差分を目で確かめる

### アプリの中

- 秘密情報をログ・クラッシュの報告・エラーの画面に出さない
- 認証情報を保存するときは、Android は Keystore（EncryptedSharedPreferences など）、Web は `localStorage` に置かない（置くなら短命のものだけにし、仕様書に書く）
- 外部への送信（SKILL.md の既定）は、何を送るかを README に書いたものだけにする

## 2. 依存パッケージの脆弱性

### 手元

| 技術 | コマンド |
|---|---|
| Node.js | `npm audit --omit=dev`（`pnpm audit`・`yarn npm audit`） |
| Python | `pip-audit`（`uvx pip-audit`） |
| Gradle（Android・Kotlin） | 依存のロックファイル（`dependencyLocking` を有効にして `./gradlew dependencies --write-locks`）を作り、OSV-Scanner で調べる |
| 全般 | `osv-scanner scan -r .`（ロックファイルを読む） |

- 修正版がある脆弱性は、その版に上げる。上げられない・修正版が無いときは、そのアプリで実際に届くか（使っている機能か、外から入力が届くか）を確かめ、重さと理由を PR に書いてユーザーに判断を頼む
- 新しい依存を足す前に、その依存が必要か、長く更新されているか、既知の脆弱性が無いかを確かめる

### CI（`assets/workflows/security.yml`）

プロジェクトの `.github/workflows/` に複製する。中のアクションはコミットの SHA で固定してあり、版はコメントに書いてある。使う時点で新しい版があれば、`references/release.md` の 3 章の方法で SHA を調べて書き換える。

- PR と main への push と週 1 回：`check-leaks.py --history`、gitleaks（履歴の秘密情報）
- PR：OSV-Scanner が、その PR で増えた脆弱性を調べる。週 1 回と main への push：全体を調べ、結果を GitHub の Security タブに出す
- 依存のマニフェストやロックファイルが無いプロジェクト（素の HTML/CSS/JS など）では、OSV-Scanner の 2 つのジョブを消す
- **非公開リポジトリ**では、`pull_request:` のトリガーと `dependencies-pr` のジョブを消す（PR ではテストだけを走らせる決まりに合わせ、漏れは PR の前に手元で調べる）。Security タブへの結果の送り込みは、非公開では GitHub の Code Security が無いと失敗するので、無ければ `dependencies-full` も消して、手元の依存の検査（上の表）で代える
- gitleaks のアクションは個人アカウントのリポジトリならライセンス不要（組織のリポジトリでは無料のライセンスキーが要る）

### Dependabot

`.github/dependabot.yml` に、使っているエコシステムを書く（Actions の版も更新させる）。

```yaml
version: 2
updates:
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
  - package-ecosystem: "gradle"
    directory: "/"
    schedule:
      interval: "weekly"
```

Node.js なら `npm`、Python なら `pip` を足す。Dependabot の PR も通常の PR と同じく、テストとリリース前の確認を経てマージする。

## 3. GitHub の設定（ユーザーに頼む）

公開リポジトリでは無料で使える。Claude からは設定を変えられないので、案内スクリプト（`references/wizard.md`）にして渡す。

```powershell
'{"security_and_analysis":{"secret_scanning":{"status":"enabled"},"secret_scanning_push_protection":{"status":"enabled"}}}' | gh api -X PATCH repos/<owner>/<repo> --input -
```

```powershell
gh api -X PUT repos/<owner>/<repo>/vulnerability-alerts
```

```powershell
gh api -X PUT repos/<owner>/<repo>/automated-security-fixes
```

4 つ目は公開リポジトリだけで行う（非公開リポジトリでは下の理由で入れない）。

```powershell
'{"state":"configured"}' | gh api -X PATCH repos/<owner>/<repo>/code-scanning/default-setup --input -
```

1 つ目は秘密情報のスキャンと push の保護（秘密情報を含む push を止める）、2 つ目は Dependabot の脆弱性の通知、3 つ目は修正の PR の自動作成、4 つ目は CodeQL（コードを動かさずに、脆弱性になりやすい書き方を探す検査）の default setup。

- CodeQL の default setup は workflow のファイルが要らず、対象の言語（Kotlin・Java・JavaScript・TypeScript・Python・GitHub Actions の workflow など）を GitHub が選ぶ。結果は Security タブと PR に出る
- 公開リポジトリは無料。非公開リポジトリは GitHub Code Security の購入が要り、無いまま実行すると拒否される（403）ので行わず、PR の前の Lint とコードレビューで代える。GitHub Actions が有効であることが前提
- PR に CodeQL の指摘が出たら、直してからマージする。直さないなら、理由とリスクを PR に書き、リリース前の確認でユーザーに判断してもらう

## 4. アプリの作りの確認

- Android は、外部から呼べる部品（`exported="true"` の Activity・Service・Receiver・Provider）と権限が必要なものだけ
- 外部から入る値（ディープリンク・共有で受け取った内容・読み込んだファイル・通信の応答）を検証してから使う。HTML・SVG・XML に埋め込む文字は、`& < > " '` を置き換えるのに加え、XML 1.0 で使えない制御文字（U+0000〜U+001F のうちタブ・改行・復帰以外）を取り除く。コミットの文やほかのサービスの文字に入っていることがあり、1 文字で画像全体が表示されなくなる。WebView を使うなら、読み込むページを限り、JavaScript からアプリの機能を呼べる範囲を最小にする
- GitHub Actions はタグ（`@v7`）ではなくコミットの SHA で固定し（タグは指す先を後から書き換えられる。`references/release.md` の 3 章）、workflow の `permissions` を必要な分だけにする
- **外部のサイトから取り込む**（スクレイピング・定期的な取得）なら、`robots.txt`（`Crawl-delay` を含む）と利用規約を確かめ、サイトごとにアクセスの間隔を決めてコードの 1 か所に置く。README に、どのサイトにどの間隔でアクセスするかを書く
- **ブラウザを自動で操作する**なら、普段使いとは別の専用のプロファイルを使い、アカウントへの自動のサインインと同期をしない設定で起動する（Edge・Chrome は Windows のアカウントで自動的にサインインし、閲覧の記録を同期し始めることがある）。初回の起動で確かめる
- 認証情報・個人情報・外部のサービスを扱うアプリでは、本格的な監査（Cloudflare の security-audit スキルなど）を別に行うことをユーザーに提案する
