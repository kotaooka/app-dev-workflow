# セキュリティの確認

秘密情報・個人情報の漏れと、依存パッケージの脆弱性を、手元・CI・GitHub の設定の 3 か所で確かめる。結果はリリース前の確認でユーザーに見せる。

## 1. 秘密情報・個人情報の漏れ

### 手元（PR を作る前に毎回）

このスキルの `assets/check-leaks.py` をプロジェクトの `scripts/` に複製して実行する。

```bash
python3 scripts/check-leaks.py .
python3 scripts/check-leaks.py . --history
```

- **FAIL（直すまでマージしない）**：秘密鍵、各種の API キー・トークン（GitHub・Google・AWS・Slack・Stripe・Anthropic・OpenAI など）、パスワード・トークンの直書き、リポジトリに入った `.env`・署名鍵（`.jks` など）・`local.properties`・`CLAUDE.local.md`・認証情報のファイル
- **WARN（1 件ずつ確かめる）**：メールアドレス（noreply・example は除く）、電話番号、プライベート IP アドレス（LAN・Tailscale など）、ユーザー名を含むパス（`C:\Users\<名前>` など）
- テストデータなど問題の無いものは、リポジトリ直下の `.leaks-allow` に正規表現を 1 行ずつ書いて除外する（例：`ShareServerAddressTest\.kt`）。除外した理由は PR に書く
- `--history` は過去のコミットの追加行も調べる。履歴に秘密情報が見つかったら、消すだけでは足りない。**その鍵・トークンを無効にして作り直す**ことをユーザーに伝え、履歴の書き換えはユーザーの了承を得てから行う

### 公開リポジトリに書かないもの

- 実機の IP アドレス・シリアル番号、PC のユーザー名を含むパス、自宅の住所・電話番号、本名のメールアドレス
- これらは CLAUDE.md ではなく、`.gitignore` に入れた `CLAUDE.local.md` に書く（Claude Code はどちらも読む）
- スクリーンショット・テストデータ・ログには、実在の人や自分のデータを使わない。ダミーにする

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

プロジェクトの `.github/workflows/` に複製する。

- PR と main への push と週 1 回：`check-leaks.py --history`、gitleaks（履歴の秘密情報）
- PR：OSV-Scanner が、その PR で増えた脆弱性を調べる。週 1 回と main への push：全体を調べ、結果を GitHub の Security タブに出す
- 依存のマニフェストやロックファイルが無いプロジェクト（素の HTML/CSS/JS など）では、OSV-Scanner の 2 つのジョブを消す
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

1 つ目は秘密情報のスキャンと push の保護（秘密情報を含む push を止める）、2 つ目は Dependabot の脆弱性の通知、3 つ目は修正の PR の自動作成。

## 4. アプリの作りの確認

- Android は、外部から呼べる部品（`exported="true"` の Activity・Service・Receiver・Provider）と権限が必要なものだけ
- 外部から入る値（ディープリンク・共有で受け取った内容・読み込んだファイル・通信の応答）を検証してから使う。WebView を使うなら、読み込むページを限り、JavaScript からアプリの機能を呼べる範囲を最小にする
- GitHub Actions の版を固定し、workflow の `permissions` を必要な分だけにする
- 認証情報・個人情報・外部のサービスを扱うアプリでは、本格的な監査（Cloudflare の security-audit スキルなど）を別に行うことをユーザーに提案する
