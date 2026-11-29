# 自動リリースと鍵の登録

コマンド例は Windows の PowerShell 7 向け。profile のシェルが違えば書き換える。

## 目次

1. 方針
2. 鍵（Secrets）の登録（ユーザーが行う）
3. workflow
4. Android の署名設定
5. リリースの手順

## 1. 方針

- リリースは GitHub Actions で自動にする。きっかけはタグ `v*`（例 `v1.2.0`）の push を既定とする（プロジェクトで別の決まりがあればそれに従う）
- 成果物（APK・zip など）は GitHub Releases に付ける
- PR ごとにテストを走らせる workflow（`on: pull_request` で `./gradlew test` など）も入れ、マージ前に通っていることを確かめられるようにする
- 署名鍵・パスワード・API キーは GitHub Secrets に置き、リポジトリにもチャットにも出さない。登録はユーザーが自分の PC の PowerShell から `gh` で行う
- Web アプリ（GitHub Pages など）は既定ブランチへのマージで公開される。それでもバージョンを残すため、リリースのときは `version.js` を書き換えてマージし、同じ番号のタグを push する。タグの workflow では `version.js` の番号とタグが一致するかを検査し、一致すれば GitHub Release（成果物なし、変更点のみ）を作る

## 2. 鍵（Secrets）の登録（ユーザーが行う）

Claude は鍵の値を見ない・受け取らない。必要な Secret の名前と、次のコマンドを報告に書いてユーザーに実行してもらう。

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

2 つ置く。アクションのメジャーバージョンと Java のバージョンは、作成時点の最新とプロジェクトの Android Gradle Plugin の要件を確かめて合わせる。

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
    tags: ["v*"]

permissions:
  contents: write

concurrency:
  group: release
  cancel-in-progress: false

jobs:
  release:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v5
        with:
          fetch-depth: 0
      - uses: actions/setup-java@v5
        with:
          distribution: temurin
          java-version: "21"
      - uses: gradle/actions/setup-gradle@v4
      - name: Restore signing key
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
        run: ./gradlew test --stacktrace
      - name: Build
        run: |
          version="${GITHUB_REF_NAME#v}"
          IFS=. read -r major minor patch <<< "${version%%-*}"
          code=$((major * 1000000 + minor * 10000 + patch * 100))
          ./gradlew assembleRelease --stacktrace "-PversionName=${version}" "-PversionCode=${code}"
      - name: Verify signing certificate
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
        run: |
          prev=$(git describe --tags --abbrev=0 --match 'v*' "${GITHUB_REF_NAME}^" 2>/dev/null || true)
          {
            echo "## 変更点"
            if [ -n "$prev" ]; then
              git log --no-merges --pretty='- %s' "${prev}..${GITHUB_REF_NAME}"
            else
              git log --no-merges --pretty='- %s' -n 30
            fi
            echo
            echo "インストール方法は README を参照してください。"
          } > release-notes.md
      - name: Publish
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          name="<app>-${GITHUB_REF_NAME}.apk"
          cp app/build/outputs/apk/release/app-release.apk "$name"
          gh release create "$GITHUB_REF_NAME" "$name" --title "<アプリ名> ${GITHUB_REF_NAME}" --notes-file release-notes.md --verify-tag --latest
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
| 前のタグからのコミットでリリースノートを作る | 何が変わったかを Release に残す |
| `concurrency` で同時に走らせない | タグを続けて push したとき、Release の作成が競合しないように |

- タグの push では `paths-ignore` が効かない。ドキュメントだけの変更ではタグを打たない
- `gradlew` に実行権限が無いと失敗する。`git update-index --chmod=+x gradlew` でコミットしておく
- 失敗したら `gh run view --log-failed` でログを読み、原因と対処を報告する。Secrets の問題ならユーザーに登録し直しを頼む（2 章）

## 4. Android の署名設定

`app/build.gradle.kts` で、署名とバージョンを環境変数・プロパティから読む。ローカルの debug ビルドは環境変数が無くても通るようにしておく。

```kotlin
android {
    defaultConfig {
        versionCode = (project.findProperty("versionCode") as String?)?.toInt() ?: 1
        versionName = project.findProperty("versionName") as String? ?: "0.0.0-dev"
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

- `versionCode` は上がり続ける必要がある（下がると上書きインストールできない）。リリースの workflow はタグの番号から `major × 1000000 + minor × 10000 + patch × 100` で決める（`v1.3.0` → `1030000`）。番号が版の順に必ず増え、CI の実行回数に左右されない
- 版と版の間が 100 以上あくので、実機で試すローカルビルドには「これから出す版の値 − 1」（`v1.3.0` を出す前なら `1029999`）を使える。入っている版より大きく、正式版より小さいので、試した後に正式版を上書きできる（`references/android.md` の 6 章）

## 5. リリースの手順

1. SKILL.md の 4 章のテストがすべて通っていることを確かめる
2. README と変更点を更新してコミットし、PR を作る。CI が通り、SKILL.md の「リリース前の確認」でユーザーの OK をもらったら Claude がマージする
3. Claude がバージョン番号を決め、既定ブランチの最新のコミットにタグを打って push する（2 の OK で足り、改めての了承は要らない）。番号はセマンティックバージョニングで、不具合修正は 3 桁目、機能追加は 2 桁目、データ形式や操作が前と両立しない変更は 1 桁目を上げる。初版は `v1.0.0`

```bash
git tag v1.2.0
git push origin v1.2.0
```

4. CI の結果を確かめる

```bash
gh run list --workflow release.yml --limit 1
gh release view v1.2.0
```

5. Release に成果物が付いたことを確かめてから、インストール方法（`references/android.md` の 7 章）とともに報告する。CI が失敗したらログ（`gh run view --log-failed`）を読み、原因と対処を報告する
