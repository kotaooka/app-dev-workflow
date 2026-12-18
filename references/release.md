# 自動リリースと鍵の登録

コマンド例は Windows の PowerShell 7 向け。profile のシェルが違えば書き換える。

## 目次

1. 方針
2. 鍵（Secrets）の登録（ユーザーが行う）
3. workflow
4. Android の署名設定
5. リリースの手順

## 1. 方針

- リリースは GitHub Actions で自動にする。版番号はリポジトリの 1 か所（Android は `version.properties`、Web は `version.js`）に書く。リリースのきっかけは、リポジトリが公開か非公開かで変える

| | 公開リポジトリ | 非公開リポジトリ |
|---|---|---|
| Actions の料金 | 標準のランナーは無料 | プランの枠から引かれる（Free は月 12 ドル分、Pro は 18 ドル分。Linux 0.006 ドル/分、Windows 0.010 ドル/分。ジョブごとに 1 分単位で切り上げ。2026-12 時点の GitHub Docs） |
| リリースのきっかけ | 版番号を上げた PR を main にマージする（案 A） | 版番号のタグ `v<版番号>` を push する（案 B） |
| PR の CI | テスト、Lint、debug 版のビルド、R8 の確認 | Linux の 1 ジョブでテストだけ（Lint は PR の前に手元で） |
| ビルド・Windows のジョブ | マージのとき | タグの push のときだけ |

- **案 A（公開）**：main への push で workflow が版番号を読み、その Release がまだ無ければテスト・ビルドしてタグと Release を作る。既にあれば何もしない。つまり「版番号を上げた PR をマージする」ことがリリースになる。Claude はタグを自分で作らない（クラウドのセッションではタグの push と作成が権限で拒否されるため、どの環境でも止まらない方式にしている）
- **案 B（非公開）**：マージではビルドしない。リリース前の確認で OK をもらい、版番号を上げた PR をマージしたあと、マージのコミットにタグ `v<版番号>` を付けて push すると、workflow がタグと版番号のファイルが合っているかを確かめてからテスト・ビルドし、Release を作る。タグは、ユーザーの PC で動いているセッションなら Claude が push する。クラウドのセッション（タグの push が拒否される）では、5 章のコマンドをユーザーに渡して実行してもらう
- 成果物（APK・zip など）は GitHub Releases に付ける
- PR ごとにテストを走らせる workflow も入れ、マージ前に通っていることを確かめられるようにする。軽くする工夫は 3 章の「CI を軽くする」
- 枠をさらに節約したい非公開リポジトリでは、ユーザーの PC に self-hosted runner を置く方法もある（2026-12 時点の Docs では課金の対象外だが、GitHub は課金を予告したことがあるので、入れる前にその時点の規定を確かめる。PC の電源が入っている間だけ動く）。公開リポジトリには使わない（他人の PR のコードが PC で動くおそれがある）
- 署名鍵・パスワード・API キーは GitHub Secrets に置き、リポジトリにもチャットにも出さない。登録はユーザーが自分の PC の PowerShell から `gh` で行う
- Web アプリ（GitHub Pages など）は既定ブランチへのマージで公開される。同じ workflow の形で `version.js` の番号を読み、その Release が無ければ GitHub Release（成果物なし、変更点のみ）を作る

## 2. 鍵（Secrets）の登録（ユーザーが行う）

Claude は鍵の値を見ない・受け取らない。Android の署名鍵は、案内スクリプト `assets/wizard/android-signing.ps1`（起動用 `android-signing.cmd`）をユーザーに渡して実行してもらうのを基本にする。署名鍵の作成、4 つの Secrets と `SIGNING_CERT_SHA256` の登録、確認までを 1 段ずつ案内する（作り方と渡し方は `references/wizard.md`）。この章の残りは、案内スクリプトが中で行っていることと、手で行う場合のコマンド。

前提：`gh auth login` 済みで、リポジトリのフォルダにいる（または `--repo <owner>/<repo>` を付ける）。

### Android の署名鍵を作る（初回だけ）

`keytool` は JDK に入っている（Android Studio なら `C:\Program Files\Android\Android Studio\jbr\bin`）。

```powershell
keytool -genkeypair -v -keystore "$HOME\keys\<app>-release.jks" -keyalg RSA -keysize 2048 -validity 10000 -alias release
```

- keystore はリポジトリの外に置き、バックアップする。失くすと同じアプリとして更新できなくなる

### 登録

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("$HOME\keys\<app>-release.jks")) | gh secret set ANDROID_KEYSTORE_BASE64
```

パスワード類は `--body` を付けずに実行すると入力を求められる（コマンド履歴に値が残らない）。

```powershell
gh secret set ANDROID_KEYSTORE_PASSWORD
```

```powershell
gh secret set ANDROID_KEY_PASSWORD
```

```powershell
gh secret set ANDROID_KEY_ALIAS --body release
```

### 確かめる

```powershell
gh secret list
```

名前が 4 つ並べば登録済み（値は表示されない）。

### 署名証明書の指紋を登録する

リリースの workflow が「正しい鍵で署名したか」を確かめるのに使う。秘密ではないので Variables に置き、CLAUDE.md にも書く。

```powershell
keytool -list -v -keystore "$HOME\keys\<app>-release.jks" -alias release
```

出力の `SHA256:` の値を使う。

```powershell
gh variable set SIGNING_CERT_SHA256 --body "<SHA256 の値>"
```

## 3. workflow

2 つ置く。下の例に書いたアクションの版はすぐ古くなる。使う時点で各アクションの最新の版を確かめ（`git ls-remote --tags https://github.com/<owner>/<action>.git` など）、`uses: actions/checkout@<40 桁のコミットの SHA> # v7.0.1` のように、コミットの SHA で固定して版をコメントに書く。タグ（`@v7`）は指す先を後から書き換えられるため、他人のアクションを経た攻撃の入口になる。`git ls-remote` に同じタグの `^{}` の行があれば、その行の SHA（タグが指すコミット）を使う。下の例は読みやすさのためタグで書いているので、写すときに SHA に置き換える。新しい版への更新は Dependabot（`references/security.md` の 2 章）が PR で知らせる。Java のバージョンはプロジェクトの Android Gradle Plugin の要件に合わせる。

### CI を軽くする

効く順に：

1. **非公開リポジトリの PR ではテストだけ**にし、APK・MSI のビルドと Windows のジョブはリリースのとき（タグの push）だけにする。ビルドは CI の時間の多くを占める
2. **`concurrency` の `cancel-in-progress: true`**：同じ PR に続けて push したら、前の実行を止める
3. **push の前に手元で同じテストを通し、作業の区切りでまとめて push する**。push の回数がそのまま CI の回数になる。細かな修正のたびに push しない
4. **ドキュメントだけの変更では走らせない**（`paths-ignore`）。ブランチ保護で必須のチェックにしている workflow に付けると、そのチェックが来ずにマージできなくなるので、その場合は付けない
5. **ジョブを 1 つにまとめる**（ジョブごとに 1 分単位で切り上げて数えるため）。Windows でしかできない確認以外は Linux で行う
6. **キャッシュと上限**：`gradle/actions/setup-gradle`（Gradle）や `actions/setup-node` の `cache`（npm）を使い、どのジョブにも `timeout-minutes` を付ける。`setup-gradle` は v6 から、既定のキャッシュが Gradle 社の独自の部品（公開リポジトリは無料、非公開リポジトリは無料の試用中で、後に大きな組織向けに有料にする予定）になった。下の例では MIT の `cache-provider: basic` を指定している。basic は依存が変わると取り直しになるので、公開リポジトリで速さを優先するなら、この指定を外して既定に戻してよい

### PR ごとのテスト（`.github/workflows/ci.yml`）

公開リポジトリの例。非公開リポジトリでは `Lint`・`Build debug APK`・`Check R8`・`upload-artifact` の段を消し、テストだけにする（Lint は PR の前に手元で走らせ、R8 はタグの push のビルドで確かめる）。

```yaml
name: ci

on:
  pull_request:
    paths-ignore:
      - "**.md"
      - "docs/**"
      - "design/**"
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: "21"
      - uses: gradle/actions/setup-gradle@v6
        with:
          cache-provider: basic
      - name: Test
        run: ./gradlew test --stacktrace
      - name: Lint
        run: ./gradlew lintDebug --stacktrace
      - name: Build debug APK
        run: ./gradlew assembleDebug --stacktrace
      - name: Check R8
        run: ./gradlew :app:minifyReleaseWithR8 --stacktrace
      - uses: actions/upload-artifact@v7
        with:
          name: <app>-pr${{ github.event.number }}-debug
          path: app/build/outputs/apk/debug/*.apk
          retention-days: 14
```

- PR の画面から debug 版の APK を落としてエミュレーターで試せる。debug 版は署名が違うので、リリース版が入った実機には上書きできない

### リリース（`.github/workflows/release.yml`）

```yaml
name: release

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: write

concurrency:
  group: release
  cancel-in-progress: false

jobs:
  release:
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - name: Decide version
        id: version
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          version=$(sed -n 's/^[[:space:]]*versionName[[:space:]]*[=:][[:space:]]*//p' version.properties | tr -d '[:space:]')
          if ! printf '%s' "$version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$'; then
            echo "::error::Version '$version' is not in the form x.y.z"
            exit 1
          fi
          tag="v${version}"
          if out=$(gh release view "$tag" 2>&1); then
            echo "$tag is already released; nothing to do" | tee -a "$GITHUB_STEP_SUMMARY"
            echo "skip=true" >> "$GITHUB_OUTPUT"
            exit 0
          elif ! printf '%s' "$out" | grep -qi "not found"; then
            echo "::error::Could not check release $tag: $out"
            exit 1
          fi
          if git rev-parse -q --verify "refs/tags/$tag" >/dev/null && [ "$(git rev-parse "$tag^{commit}")" != "$GITHUB_SHA" ]; then
            echo "::error::Tag $tag already exists on another commit without a release; delete the tag or raise the version"
            exit 1
          fi
          {
            echo "skip=false"
            echo "version=$version"
            echo "tag=$tag"
          } >> "$GITHUB_OUTPUT"
      - uses: actions/setup-java@v6
        if: steps.version.outputs.skip == 'false'
        with:
          distribution: temurin
          java-version: "21"
      - uses: gradle/actions/setup-gradle@v6
        if: steps.version.outputs.skip == 'false'
        with:
          cache-provider: basic
      - name: Restore signing key
        if: steps.version.outputs.skip == 'false'
        env:
          KEYSTORE_BASE64: ${{ secrets.ANDROID_KEYSTORE_BASE64 }}
          KEYSTORE_PASSWORD: ${{ secrets.ANDROID_KEYSTORE_PASSWORD }}
          KEY_ALIAS: ${{ secrets.ANDROID_KEY_ALIAS }}
          KEY_PASSWORD: ${{ secrets.ANDROID_KEY_PASSWORD }}
        run: |
          if [ -z "$KEYSTORE_BASE64" ] || [ -z "$KEYSTORE_PASSWORD" ] || [ -z "$KEY_ALIAS" ] || [ -z "$KEY_PASSWORD" ]; then
            echo "::error::Signing secrets are missing (ANDROID_KEYSTORE_BASE64, ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS, ANDROID_KEY_PASSWORD)"
            exit 1
          fi
          echo "$KEYSTORE_BASE64" | base64 -d > "$RUNNER_TEMP/release.jks"
          {
            echo "ANDROID_KEYSTORE_PATH=$RUNNER_TEMP/release.jks"
            echo "ANDROID_KEYSTORE_PASSWORD=$KEYSTORE_PASSWORD"
            echo "ANDROID_KEY_ALIAS=$KEY_ALIAS"
            echo "ANDROID_KEY_PASSWORD=$KEY_PASSWORD"
          } >> "$GITHUB_ENV"
      - name: Test
        if: steps.version.outputs.skip == 'false'
        run: ./gradlew test --stacktrace
      - name: Build
        if: steps.version.outputs.skip == 'false'
        run: ./gradlew assembleRelease --stacktrace
      - name: Verify signing certificate
        if: steps.version.outputs.skip == 'false'
        env:
          EXPECTED: ${{ vars.SIGNING_CERT_SHA256 }}
        run: |
          apksigner=$(ls "$ANDROID_HOME"/build-tools/*/apksigner | sort -V | tail -1)
          actual=$("$apksigner" verify --print-certs app/build/outputs/apk/release/app-release.apk | sed -n 's/.*SHA-256 digest: //p' | head -1)
          echo "Signing certificate SHA-256: $actual" | tee -a "$GITHUB_STEP_SUMMARY"
          if [ -z "$actual" ]; then
            echo "::error::The APK is not signed"
            exit 1
          fi
          expected=$(printf '%s' "$EXPECTED" | tr -d ': ' | tr 'A-F' 'a-f')
          if [ -n "$expected" ] && [ "$expected" != "$actual" ]; then
            echo "::error::Signing certificate does not match SIGNING_CERT_SHA256"
            exit 1
          fi
      - name: Release notes
        if: steps.version.outputs.skip == 'false'
        env:
          TAG: ${{ steps.version.outputs.tag }}
        run: |
          prev=$(git describe --tags --abbrev=0 --match 'v*' --exclude "$TAG" HEAD 2>/dev/null || true)
          {
            echo "## 変更点"
            if [ -n "$prev" ]; then
              git log --no-merges --pretty='- %s' "${prev}..HEAD"
            else
              git log --no-merges --pretty='- %s' -n 30
            fi
            echo
            echo "インストール方法は README を参照してください。"
          } > release-notes.md
      - name: Publish
        if: steps.version.outputs.skip == 'false'
        env:
          GH_TOKEN: ${{ github.token }}
          TAG: ${{ steps.version.outputs.tag }}
        run: |
          name="<app>-${TAG}.apk"
          cp app/build/outputs/apk/release/app-release.apk "$name"
          files=("$name")
          if [ -f app/build/outputs/mapping/release/mapping.txt ]; then
            cp app/build/outputs/mapping/release/mapping.txt "<app>-${TAG}-mapping.txt"
            files+=("<app>-${TAG}-mapping.txt")
          fi
          gh release create "$TAG" "${files[@]}" --target "$GITHUB_SHA" --title "<アプリ名> ${TAG}" --notes-file release-notes.md --latest
      - name: Remove signing key
        if: always()
        run: rm -f "$RUNNER_TEMP/release.jks"
```

この workflow に入れてある安全策と、その理由：

| 安全策 | 理由 |
|---|---|
| Secrets が 1 つでも欠けていたら止める | 署名の違う（または未署名の）APK を出すと、入っているアプリに上書きできない。debug 鍵で代わりに署名してはいけない |
| 署名証明書の SHA-256 をログとジョブの要約に出し、リポジトリ変数 `SIGNING_CERT_SHA256` と比べる | Secrets を登録し直したときなどに、別の鍵で署名されるのを防ぐ |
| テストが落ちたら止める | 壊れた版を出さない |
| 鍵ファイルを最後に必ず消す（`if: always()`） | 途中で失敗しても鍵を残さない |
| 前の版のタグからのコミットでリリースノートを作る | 何が変わったかを Release に残す |
| `concurrency` で同時に走らせない | マージが続いたとき、Release の作成が競合しないように（待ちは 1 件しか残らないので、続けてマージすると途中の版の Release が出ないことがある。下の注意） |
| 版番号の Release が既にあれば何もしない | 版番号を上げない PR（README の修正など）をマージしてもリリースされない |
| 同じ番号のタグが別のコミットに残っていたら止める | 古いコミットの中身で Release が作られるのを防ぐ |
| 版番号が `x.y.z` の形でなければ止める | 読み取りに失敗して `v` だけのタグができるのを防ぐ |
| Release の有無を確かめられないとき（API の一時的なエラーなど）は止める | 「無い」と誤って判定して作成に進むのを防ぐ |
| main 以外のブランチでは動かさない（手動実行を含む） | マージしていないコードが Release になるのを防ぐ |

- Web アプリは `version.properties` の代わりに `version.js` から読む：`version=$(sed -n 's/.*VERSION[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' version.js)`。あとは同じ（ビルドと署名の段は無く、Release に成果物は付けない）
- 版番号を上げた PR を短い間に続けてマージすると、待ち行列の仕組みで途中の版の実行が取り消され、その版の Release が出ないことがある。版番号を上げる PR は、前の Release ができたのを確かめてから次をマージする
- `gradlew` に実行権限が無いと失敗する。`git update-index --chmod=+x gradlew` でコミットしておく
- 失敗したら `gh run view --log-failed` でログを読み、原因と対処を報告する。Secrets の問題ならユーザーに登録し直しを頼む（2 章）

### 予定の時刻に動く workflow（定期の更新）

活動の取り込み・プロフィールの更新など、`schedule:` で動いて main にコミットするもの。

- 予定の実行は数分〜数十分待たされることがある。既定ではキューに入った時点のコミットを取り出すので、その間に main が進むと push が拒否される。`actions/checkout` に `ref: ${{ github.event.repository.default_branch }}` を付けて動き出した時点の main を取り出し、push が拒否されたら最新の main を取り直して作り直す（3 回まで。テストも通し直す）
- 自動のコミットはボット名義にする（`github-actions[bot]` と `41898213+github-actions[bot]@users.noreply.github.com`）。本人の活動に数えないため
- 予定の実行は、知らないうちに動かなくなることがある。公開リポジトリで 60 日間活動が無いと GitHub が止めるほか、理由が分からず止まることもある。作ったら最初の 1〜2 回が動いたことを `gh run list --workflow <名前>` で確かめる。止まっていたら、cron の分を書き換えて push すると登録し直せる
- 同時に動かない設定（`concurrency`）を付ける。手動の実行と予定の実行が重なっても、片方の push が拒否されないように

### Issue やイベントで動く workflow

Issue のフォームで頼むと追加・公開まで進むものなど。

- `concurrency` の待ち行列には **1 件しか残らない**。待っている実行があるところに次が来ると、前の待ちは取り消される（`cancel-in-progress: false` でも同じ）。workflow 全体に付けると、job の `if` で何もしない実行（他人の Issue など）まで並び、本当に処理したい実行を取り消す。条件を満たした job にだけ付ける
- 待つ間に状況が変わる（Issue が閉じられた、内容が書き換えられた）ので、処理の直前に最新の状態を読み直す
- フォームの欄の名前と、workflow の条件（ラベル・欄の見出し）が食い違うと何も起きない。この対応はテストで確かめる
- 処理が終わったことの報告（コメント・Issue を閉じる）は、公開まで済んでから行う

### 非公開リポジトリ：タグの push でリリースする（案 B）

上の `release.yml` の `on:`・`jobs.release.if`・`Decide version` の段を次に差し替える。`skip` は常に `false` になるので、後ろの段（鍵・テスト・ビルド・署名の確認・リリースノート・公開）はそのまま使える。Windows の MSI などを作るジョブも、この workflow に置く。

```yaml
on:
  push:
    tags: ["v*"]

jobs:
  release:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - name: Decide version
        id: version
        env:
          GH_TOKEN: ${{ github.token }}
          TAG: ${{ github.ref_name }}
        run: |
          version=$(sed -n 's/^[[:space:]]*versionName[[:space:]]*[=:][[:space:]]*//p' version.properties | tr -d '[:space:]')
          if ! printf '%s' "$version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$'; then
            echo "::error::Version '$version' is not in the form x.y.z"
            exit 1
          fi
          if [ "$TAG" != "v${version}" ]; then
            echo "::error::Tag $TAG does not match version.properties ($version)"
            exit 1
          fi
          git fetch --no-tags origin main
          if ! git merge-base --is-ancestor "$GITHUB_SHA" origin/main; then
            echo "::error::Tag $TAG is not on main"
            exit 1
          fi
          if out=$(gh release view "$TAG" 2>&1); then
            echo "::error::Release $TAG already exists"
            exit 1
          elif ! printf '%s' "$out" | grep -qi "not found"; then
            echo "::error::Could not check release $TAG: $out"
            exit 1
          fi
          {
            echo "skip=false"
            echo "version=$version"
            echo "tag=$TAG"
          } >> "$GITHUB_OUTPUT"
```

| 安全策 | 理由 |
|---|---|
| タグと版番号のファイルが合わなければ止める | 番号を上げ忘れたまま、前の版と同じ番号の成果物を出さない |
| main に入っていないコミットのタグなら止める | マージしていないコードが Release になるのを防ぐ |
| 同じ番号の Release が既にあれば止める | 出した版を上書きしない |
| Release の有無を確かめられないときは止める | 一時的なエラーのままビルドして枠を無駄にしない |

- `gh release create` は push されたタグをそのまま使う（`--target` は無視される）
- Web アプリは、案 A と同じく `version.js` から読む（上の注意の `sed`）


## 4. Android の署名設定

版番号はリポジトリの直下の `version.properties` の 1 か所に書く。

```properties
versionName=1.3.0
```

`app/build.gradle.kts` で、版番号をこのファイルから、署名を環境変数から読む。`versionCode` は版番号から計算する。ローカルの debug ビルドは環境変数が無くても通るようにしておく。

```kotlin
val appVersionName: String = java.util.Properties().apply {
    rootProject.file("version.properties").inputStream().use { load(it) }
}.getProperty("versionName")
val appVersionCode: Int = appVersionName.substringBefore("-").split(".").map { it.toInt() }
    .let { (major, minor, patch) -> major * 1000000 + minor * 10000 + patch * 100 }

android {
    defaultConfig {
        versionName = project.findProperty("versionName") as String? ?: appVersionName
        versionCode = (project.findProperty("versionCode") as String?)?.toInt() ?: appVersionCode
    }
    signingConfigs {
        create("release") {
            storeFile = System.getenv("ANDROID_KEYSTORE_PATH")?.let { file(it) }
            storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
            keyAlias = System.getenv("ANDROID_KEY_ALIAS")
            keyPassword = System.getenv("ANDROID_KEY_PASSWORD")
        }
    }
    buildTypes {
        release {
            signingConfig = signingConfigs.getByName("release")
        }
    }
}
```

- `versionCode` は上がり続ける必要がある（下がると上書きインストールできない）。版番号から `major × 1000000 + minor × 10000 + patch × 100` で決める（`1.3.0` → `1030000`）。番号が版の順に必ず増え、CI の実行回数に左右されない。minor と patch は 99 までにする
- 版と版の間が 100 以上あくので、実機で試すローカルビルドには「これから出す版の値 − 1」（`v1.3.0` を出す前なら `1029999`）を使える。入っている版より大きく、正式版より小さいので、試した後に正式版を上書きできる（`references/android.md` の 6 章）

## 5. リリースの手順

1. 版番号を決める。セマンティックバージョニングで、不具合修正は 3 桁目、機能追加は 2 桁目、データ形式や操作が前と両立しない変更は 1 桁目を上げる。初版は `1.0.0`
2. 同じ PR の中で、版番号のファイル（`version.properties` か `version.js`）と README・変更点を更新する
3. SKILL.md の 4 章のテストを通し、「リリース前の確認」でユーザーの OK をもらってから Claude がマージする（改めての了承は要らない）。公開リポジトリ（案 A）ではマージがそのままリリースになる
   - 非公開リポジトリ（案 B）では、マージのあとに main のマージのコミットへタグを付けて push する（OK はリリース前の確認でもらったものでよい）。クラウドのセッションでタグの push が拒否されたら、次のコマンドをユーザーに渡す

```powershell
git switch main
git pull
git tag v1.3.0
git push origin v1.3.0
```

4. release workflow の結果を確かめる

```bash
gh run list --workflow release.yml --limit 1
gh release view v1.3.0
```

5. Release に成果物が付いたことを確かめてから、インストール方法（`references/android.md` の 7 章）とともに報告する。workflow が失敗したらログ（`gh run view --log-failed`）を読み、原因と対処を報告する

- `gh` が使えない環境（クラウドのセッションで GraphQL が拒否されるなど）では、REST API（`gh api repos/<owner>/<repo>/actions/runs`、`gh api repos/<owner>/<repo>/releases/tags/<tag>`）で確かめる
- 版番号を上げない PR は、マージしてもリリースされない。リリースしたいのに番号を上げ忘れたら、番号を上げる PR を追加で出す
- 非公開リポジトリでタグの workflow が失敗したら、原因を直す PR をマージしたあと、タグを消して（`git push origin :refs/tags/v1.3.0`、`git tag -d v1.3.0`）新しいマージのコミットに付け直す。Release が既にできていたら、タグを付け直さずに版番号を上げる
