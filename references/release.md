# 自動リリースと鍵の登録

コマンド例は Windows の PowerShell 7 向け。profile のシェルが違えば書き換える。

## 目次

1. 方針
2. 鍵（Secrets）の登録（ユーザーが行う）
3. workflow
4. Android の署名設定
5. リリースの手順

## 1. 方針

- リリースは GitHub Actions で自動にする。きっかけは既定ブランチ（main）への push（PR のマージ）。版番号はリポジトリの 1 か所（Android は `version.properties`、Web は `version.js`）に書き、その番号の Release がまだ無ければ、workflow がテスト・ビルドしてタグ `v<版番号>` と Release を作る。既にあれば何もしない
- つまり「版番号を上げた PR をマージする」ことがリリースになる。Claude はタグを自分で作らない（クラウドのセッションではタグの push と作成が権限で拒否されるため、どの環境でも止まらない方式にしている）
- 成果物（APK・zip など）は GitHub Releases に付ける
- PR ごとにテストを走らせる workflow（`on: pull_request` で `./gradlew test` など）も入れ、マージ前に通っていることを確かめられるようにする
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

2 つ置く。下の例に書いたアクションの版はすぐ古くなる。使う時点で各アクションの最新の版を確かめ（`git ls-remote --tags https://github.com/<owner>/<action>.git` など）、版を固定して使う。Java のバージョンはプロジェクトの Android Gradle Plugin の要件に合わせる。

### PR ごとのテスト（`.github/workflows/ci.yml`）

```yaml
name: ci

on:
  pull_request:
  workflow_dispatch:

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-java@v5
        with:
          distribution: temurin
          java-version: "21"
      - uses: gradle/actions/setup-gradle@v4
      - name: Test
        run: ./gradlew test --stacktrace
      - name: Build debug APK
        run: ./gradlew assembleDebug --stacktrace
      - uses: actions/upload-artifact@v4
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
      - uses: actions/checkout@v5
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
      - uses: actions/setup-java@v5
        if: steps.version.outputs.skip == 'false'
        with:
          distribution: temurin
          java-version: "21"
      - uses: gradle/actions/setup-gradle@v4
        if: steps.version.outputs.skip == 'false'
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
          gh release create "$TAG" "$name" --target "$GITHUB_SHA" --title "<アプリ名> ${TAG}" --notes-file release-notes.md --latest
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
| `concurrency` で同時に走らせない | マージが続いたとき、Release の作成が競合しないように |
| 版番号の Release が既にあれば何もしない | 版番号を上げない PR（README の修正など）をマージしてもリリースされない |
| 同じ番号のタグが別のコミットに残っていたら止める | 古いコミットの中身で Release が作られるのを防ぐ |
| 版番号が `x.y.z` の形でなければ止める | 読み取りに失敗して `v` だけのタグができるのを防ぐ |
| Release の有無を確かめられないとき（API の一時的なエラーなど）は止める | 「無い」と誤って判定して作成に進むのを防ぐ |
| main 以外のブランチでは動かさない（手動実行を含む） | マージしていないコードが Release になるのを防ぐ |

- Web アプリは `version.properties` の代わりに `version.js` から読む：`version=$(sed -n 's/.*VERSION[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' version.js)`。あとは同じ（ビルドと署名の段は無く、Release に成果物は付けない）
- 版番号を上げた PR を短い間に続けてマージすると、待ち行列の仕組みで途中の版の実行が取り消され、その版の Release が出ないことがある。版番号を上げる PR は、前の Release ができたのを確かめてから次をマージする
- `gradlew` に実行権限が無いと失敗する。`git update-index --chmod=+x gradlew` でコミットしておく
- 失敗したら `gh run view --log-failed` でログを読み、原因と対処を報告する。Secrets の問題ならユーザーに登録し直しを頼む（2 章）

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
3. SKILL.md の 4 章のテストを通し、「リリース前の確認」でユーザーの OK をもらってから Claude がマージする（改めての了承は要らない）。マージがそのままリリースになる
4. release workflow の結果を確かめる

```bash
gh run list --workflow release.yml --limit 1
gh release view v1.3.0
```

5. Release に成果物が付いたことを確かめてから、インストール方法（`references/android.md` の 7 章）とともに報告する。workflow が失敗したらログ（`gh run view --log-failed`）を読み、原因と対処を報告する

- `gh` が使えない環境（クラウドのセッションで GraphQL が拒否されるなど）では、REST API（`gh api repos/<owner>/<repo>/actions/runs`、`gh api repos/<owner>/<repo>/releases/tags/<tag>`）で確かめる
- 版番号を上げない PR は、マージしてもリリースされない。リリースしたいのに番号を上げ忘れたら、番号を上げる PR を追加で出す
