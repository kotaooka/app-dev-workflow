# Android（スマホ・Fire TV）

コマンド例は Windows の PowerShell 7 向け。profile のシェルが違えば書き換える。

## 目次

1. 対象の端末
2. インタビューで追加で聞くこと
3. Fire TV 対応で必要なこと
4. データの移行（書き出し・読み込み）
5. ローカルのエミュレーターで確かめる
6. 実機で確かめる（Claude が行う）
7. 実機へのインストール（adb）
8. バージョン情報とリポジトリへのリンク
9. 更新
10. 画面の作り（Jetpack Compose）
11. 画面の確認（仕上げチェックリスト）
12. リリース版を小さく・軽くする

## 1. 対象の端末

対象はユーザーの手持ちの端末（profile の「手持ちの端末」）。

- `minSdk` は、手持ちの端末で一番古いものの API レベルに合わせる（例：Fire OS 7 の Fire TV なら 28）。スマホ専用のアプリでも、特に理由が無ければ同じ値にしておく
- `targetSdk` と `compileSdk` は作成時点の最新の安定版にする
- 一番古い端末より新しい API の機能を使うときは `Build.VERSION.SDK_INT` で分岐する
- Fire OS と Android の対応：Fire OS 7 は Android 9（API 28）、Fire OS 8 は Android 11（API 30）
- Fire TV の新しい機種には Vega OS（Android ではない）で動くものがあり、APK を入れられない（例：2025 年の Fire TV Stick 4K Select）。端末が増えたら、Fire OS か Vega OS かを確かめる

## 2. インタビューで追加で聞くこと

- 対象：スマホだけか、Fire TV（テレビ）もか。両方なら 1 つの APK で両対応にするのを既定とする
- パッケージ名（例 `io.github.<user>.<app>`）。公開後は変えられないので最初に決める
- 権限（ネットワーク・ストレージ・カメラなど）。要らない権限は付けない

## 3. Fire TV 対応で必要なこと

Fire TV はタッチ画面が無く、リモコンの十字キーで操作する。スマホ向けのまま入れると、ホーム画面に出ない・操作できない画面ができる。

- `AndroidManifest.xml`
  - 起動 Activity に `android.intent.category.LEANBACK_LAUNCHER` を加える
  - `<uses-feature android:name="android.software.leanback" android:required="false" />`
  - `<uses-feature android:name="android.hardware.touchscreen" android:required="false" />`
  - `<application android:banner="@drawable/banner">`（320×180 px のバナー画像）
- すべての操作できる要素にフォーカスが当たり、十字キーで順に移れること。フォーカス中の要素が見て分かること
- 戻るボタンで前の画面に戻れること
- 完了の条件に「リモコン（十字キー・決定・戻る）だけで全画面を操作できる」と、11 章の Fire TV のフォーカスの項目を入れる。フォーカスの不具合は実機で見つかって何度も直すことになりやすいので、作る前に決めておく
- 見た目の決め方は `references/design.md`。Fire TV は離れて見るので、文字を大きく、細い字体を避け、画面の端は Android TV の指針どおり左右 48 dp・上下 27 dp をあける

## 4. データの移行（書き出し・読み込み）

データを保存するアプリには必ず付ける（SKILL.md の既定）。

- 形式は JSON。先頭に `"schemaVersion"` と `"app"`（パッケージ名）を入れ、読み込み時に検査する。古い版の形式は変換して読み込む
- スマホ：ストレージアクセスフレームワーク（`ActivityResultContracts.CreateDocument` / `OpenDocument`）でユーザーが保存先・読み込むファイルを選ぶ。ストレージ権限は要らない
- Fire TV：ファイルを選ぶ画面が無い、または使いにくいことがある。アプリ専用フォルダ（`getExternalFilesDir(null)`）への書き出し・読み込みも用意し、PC とは adb でやり取りする

```powershell
adb -s <端末> pull /sdcard/Android/data/<パッケージ名>/files/backup.json .\backup.json
```

```powershell
adb -s <端末> push .\backup.json /sdcard/Android/data/<パッケージ名>/files/backup.json
```

- スマホで書き出したファイルを Fire TV で読み込める（逆も）ことを、両方の端末の構成がある場合は確かめる
- 読み込みは上書きか追加かを仕様で決め、上書きの前には確認を出す

## 5. ローカルのエミュレーターで確かめる

エミュレーターはユーザーの PC（Windows）にある。Claude がその PC 上で動いている（ローカルの Claude Code、またはクラウドのセッションに PC を接続している）ときは、Claude が直接使ってよい。PC につながっていないクラウドのセッションでは、ユーザーの PC に接続を依頼するか（list_computer_folders → request_computer_folder）、ユーザーに次のコマンドの実行を頼む。

`emulator` と `adb` は Android SDK の `emulator` と `platform-tools` にある。PATH に無ければ `$env:LOCALAPPDATA\Android\Sdk\` 以下を探す。

```powershell
emulator -list-avds
```

```powershell
Start-Process emulator -ArgumentList "-avd", "<AVD名>"
```

```powershell
adb wait-for-device
```

```powershell
.\gradlew.bat assembleDebug
```

```powershell
adb -e install -r app\build\outputs\apk\debug\app-debug.apk
```

```powershell
adb -e shell am start -n <パッケージ名>/.MainActivity
```

スクリーンショット（端末内に保存してから取り出す）：

```powershell
adb -e shell screencap -p /sdcard/screen.png
```

```powershell
adb -e pull /sdcard/screen.png .\screen.png
```

ログ（落ちたとき）：

```powershell
adb -e logcat -d *:E
```

- 確認に使う AVD は 2 つ。スマホは手持ちのスマホと同じ API レベルのスマホ用イメージ、Fire TV は手持ちの Fire TV と同じ API レベルの Android TV 用イメージ。無ければユーザーに作成を頼む（Android Studio の Device Manager）
- 十字キーの操作は `adb -e shell input keyevent DPAD_DOWN`（`DPAD_UP` `DPAD_LEFT` `DPAD_RIGHT` `DPAD_CENTER` `BACK`）で再現できる
- 複数の AVD を同時に起動したときは `-e` ではなく `-s emulator-5554` のように指定する
- 自動テスト（`.\gradlew.bat test`、エミュレーターが要るものは `.\gradlew.bat connectedAndroidTest`）があれば実行する
- エミュレーターで確かめられるのは動作まで。実機固有の問題（画面サイズ・性能・リモコンの癖）は「実機で未確認」と書く

## 6. 実機で確かめる（Claude が行う）

エミュレーターでは分からない、実際の画面サイズ・リモコンの癖・回線断の挙動を確かめる。Claude がユーザーの PC 上で動いていて（ローカルの Claude Code、またはクラウドのセッションに PC を接続している）、実機が adb でつながるときに行う。

### つなぐ

- 接続方法は CLAUDE.md の「実機」に書いてある。無ければユーザーに聞き、つながったら CLAUDE.md に書き足す
- Fire TV：`adb connect <IP>:5555`。Wi-Fi を切ると adb も切れる
- スマホ：USB ならシリアルで、ワイヤレスデバッグならポートが毎回変わるので `adb mdns services` で探すか、画面の「IP アドレスとポート」をユーザーに聞く。画面がすぐロックされるので、操作の前にユーザーに解除を頼む
- 複数台つながるので、コマンドには必ず `-s <シリアルか IP:ポート>` を付ける

### 守ること

- 実機に入っているのはユーザーが実際に使っているアプリとデータ。アンインストール・`pm clear`・データ削除は、ユーザーの許可なくしない。データを消す試験（書き出し → 削除 → 読み込み）はエミュレーターで行う
- 上書きインストールできるのは、同じ署名鍵で、`versionCode` が入っている版以上のものだけ。debug 版は署名が違うので入れない（入れるにはアンインストールが要り、データが消える）

### 試す版を入れる

入っている版を確かめる。

```powershell
adb -s <端末> shell dumpsys package <パッケージ名> | Select-String "versionCode|versionName"
```

ローカルでリリース鍵の署名つきビルドを作る。署名の設定は環境変数 `ANDROID_KEYSTORE_PATH`・`ANDROID_KEYSTORE_PASSWORD`・`ANDROID_KEY_ALIAS`・`ANDROID_KEY_PASSWORD` から読む（`references/release.md` の 4 章）ので、その PC のユーザー環境変数に設定されていること。無ければユーザーに設定を頼む（Claude は値を受け取らない）。`versionCode` は、これから出す版の値から 1 引いた値にする。入っている版より大きく、正式なリリース版よりは小さくなるので、試した後に正式版を上書きできる（番号の決め方は `references/release.md` の 4 章）。PowerShell では `-P` の引数を引用符で囲む（囲まないと `=` で分割される）。

```powershell
.\gradlew.bat assembleRelease "-PversionCode=1029999" "-PversionName=1.3.0-local"
```

```powershell
adb -s <端末> install -r app\build\outputs\apk\release\app-release.apk
```

### 画面と操作を確かめる

- スクリーンショット・十字キーの操作は 5 章と同じコマンドに `-s <端末>` を付ける
- 画面の要素とフォーカスの位置は、画面の構造を書き出して確かめる。Fire TV で「今どこにフォーカスがあるか」を見るのに使える（`focused="true"` の要素を探す）

```powershell
adb -s <端末> shell uiautomator dump /sdcard/ui.xml
```

```powershell
adb -s <端末> pull /sdcard/ui.xml .\ui.xml
```

### 回線が切れたときの挙動

Wi-Fi 経由の adb は回線を切ると切れるので、端末上でスクリプトを動かし、切断中の画面を端末に保存させて、再接続後に取り出す（Fire TV で動くことを確かめた方法）。

```powershell
adb -s <端末> shell "nohup sh -c 'svc wifi disable; sleep 45; screencap -p /sdcard/n1.png; uiautomator dump /sdcard/n1.xml; svc wifi enable' >/dev/null 2>&1 &"
```

1 分ほど待って `adb connect` し直し、`/sdcard/n1.png` と `/sdcard/n1.xml` を pull する。USB でつないだスマホなら adb は切れないので、そのまま観察できる。

### 報告

- 実機で確かめたものは「実機（Fire TV）で確認」のように端末名を書く。確かめていない端末は「未確認」
- 新しく分かった接続方法・癖は CLAUDE.md に書き足す

## 7. 実機へのインストール（adb）

ユーザーが自分の PC から行う。報告には、そのアプリ用に値を埋めたコマンドを添える。

### スマホ（ワイヤレスデバッグ）

1. 開発者向けオプション → ワイヤレスデバッグをオン → 「ペア設定コードによるデバイスのペア設定」
2. 画面の IP アドレス・ポート・コードで：

```powershell
adb pair <IP>:<ペア設定用ポート>
```

```powershell
adb connect <IP>:<接続用ポート>
```

USB でつなぐ場合は、USB デバッグをオンにしてケーブルで接続すればこの手順は要らない。

### Fire TV

1. 設定 → マイ Fire TV → 開発者オプション → ADB デバッグをオン（開発者オプションが無ければ、マイ Fire TV → バージョン情報 → 端末名を 7 回選ぶと出る）
2. 設定 → マイ Fire TV → バージョン情報 → ネットワーク で IP アドレスを見て：

```powershell
adb connect <IP>:5555
```

初回は Fire TV の画面に出る接続許可を承認する。

### インストール

```powershell
gh release download --repo <owner>/<repo> --pattern "*.apk" --dir .\release --clobber
```

```powershell
adb devices
```

```powershell
adb -s <adb devices に出た名前> install -r (Get-ChildItem .\release\*.apk | Select-Object -First 1).FullName
```

- `-r` は上書きインストール。署名鍵が前の版と違うと `INSTALL_FAILED_UPDATE_INCOMPATIBLE` で失敗する（その場合はアンインストールが必要で、アプリ内のデータは消える）
- 複数台つないでいるときは `-s` で送り先を指定する

## 8. バージョン情報とリポジトリへのリンク

- 設定画面かアプリ情報の画面に、バージョン番号とリポジトリの URL を出す
- 番号は `packageManager.getPackageInfo(packageName, 0).versionName` で読む。Gradle が `version.properties` から `versionName` を入れる（`references/release.md` の 4 章）ので、コードに番号を書かない
- スマホ：リンクを押すとブラウザで開く（`Intent.ACTION_VIEW`）
- Fire TV：ブラウザが無いことがあるので、URL を文字で出し、スマホで読める QR コードも出す。QR の生成に ZXing の core（Apache-2.0、MIT と両立）を使ってよい。`ACTION_VIEW` を使う場合は、開けるアプリが無いときに落ちないようにする

## 9. 更新

ストアを通さないので自動では更新されない。既定は、新しい Release が出たら 7 章の手順で `install -r` し直す（データは残る）。

- 更新の手間が大きいアプリでは、起動時に GitHub Releases の最新版（`https://api.github.com/repos/<owner>/<repo>/releases/latest`）を確かめて新しい版を知らせる機能を、インタビューで提案する。付けるとネットワーク権限が要る
- 上書きインストールの条件：同じパッケージ名・同じ署名鍵・`versionCode` が前より大きい

## 10. 画面の作り（Jetpack Compose）

テストを先に書けるように、画面と処理を分ける。

- 処理（計算・判定・データの変換）は画面の部品に書かず、ViewModel かその下の普通のクラスに置く。そこを単体テストする
- 画面の状態は 1 か所（ViewModel の `StateFlow` など）に持ち、画面は状態を受け取って描くだけにする。操作はイベントとして上に返す（状態は上から下、イベントは下から上）
- 画面の部品は状態を持たない形を基本にし、小さく分ける。状態を持つ部品は外側に 1 つ
- 状態の購読は `collectAsStateWithLifecycle` を使う（画面が見えていないときに無駄に動かさない）
- 画面を回転しても消えては困る入力は `rememberSaveable`、それ以外の一時的な表示状態だけ `remember`
- `LazyColumn` などの一覧には `key` を付ける。長い一覧に `Column` ＋スクロールを使わない
- 色・文字の大きさは `MaterialTheme` に定義したテーマから使い、部品に直接書かない。ライトとダークの両方を定義する
- 画面のテストで探す要素には `Modifier.testTag` を付ける。意味のあるアイコンには `contentDescription`、飾りのアイコンには `null`
- プレビュー（`@Preview`）はライト・ダーク・大きい文字の 3 つを用意する

### Material 3 に沿う（スマホ）

Android の利用者が迷わないよう、構造と操作は Material 3 に沿い、アプリの個性は配色・書体・形のテーマで出す。iPhone の画面の作りを持ち込まない。

- 移動の部品は画面の幅に合わせる：狭い幅は下のナビゲーションバー（行き先 3〜5）、広い幅（タブレット・横向き）はナビゲーションレールかドロワー
- 戻る操作（戻るボタン・予測型の戻るジェスチャー）を必ず効かせる。閉じ込めたり横取りしたりしない
- 画面の文脈は上のアプリバー、その画面の主な操作が 1 つならフローティングボタン（1 画面に 1 つまで）
- 部品は Material 3 のもの（ボタン 4 種、チップ、スイッチ、ボトムシート、ダイアログなど）を使う。似た部品を自作しない
- 一時的な知らせはスナックバー（必要なら操作つき）。ダイアログは、止めて判断してもらう必要があるときだけ
- 文字は `MaterialTheme.typography` の役割（Display・Headline・Title・Body・Label）で指定し、画面ごとに大きさを決めない。単位は sp
- 色は役割（`primary`・`onPrimary`・`surface`・`outline`・`error` など）で指定し、色の値を直接書かない。端末の壁紙から色を作る Dynamic Color（Android 12 以降）は、デザイン計画の配色を優先するなら使わない。使う場合も、使えない端末のための固定の配色を用意する
- 面の高さは Material の面の色の段階で表し、任意の影を足さない。重なりや奥行きの見せ方は `references/design.md` の 11 章の表現の強さに従い、その範囲で Material の高さ（elevation）を使う
- 画面の切り替えは Material の動き（コンテナの変形、共通の軸、フェードスルー）を使う。時間と曲線は `references/design.md` の「動きの決まり」
- Fire TV は Material 3 のスマホの作りではなく、3 章（十字キーとフォーカス）を優先する

## 11. 画面の確認（仕上げチェックリスト）

リリース前の確認の前に、エミュレーター（必要なら実機）で次を確かめる。設定を変えたら確認後に元に戻す（実機ではユーザーの許可なく設定を変えない）。

### スマホ

- [ ] 押せる要素はすべて 48×48 dp 以上で、押したときに反応（リップルなど）がある
- [ ] 無効な要素は見て分かり、押しても何も起きない
- [ ] 画面の端まで描く表示（Android 15 以降の対象では必須）で、ステータスバー・ナビゲーションバー・カメラの切り欠きに内容や操作が隠れない
- [ ] 固定のバーの下にスクロールする内容が隠れない
- [ ] 文字サイズを最大にしても崩れない・切れない（`adb shell settings put system font_scale 2.0`、戻すときは `1.0`）
- [ ] ダークテーマで別に確かめた（`adb shell cmd uimode night yes`、戻すときは `no`）。文字と背景、区切り線、押した状態が両テーマで見分けられる
- [ ] 横向きでも使える、または縦固定にした理由が仕様にある
- [ ] TalkBack で読み上げる順番が見た目の順番と同じで、操作要素の名前が分かる。選択・展開などの状態も読み上げられる
- [ ] 色だけで情報を伝えていない（異常値は色に加えて記号や文字でも示す）
- [ ] スワイプだけでできる操作に、ボタンなどの代わりがある
- [ ] アイコンは 1 つのアイコン集でそろえ、絵文字をアイコン代わりにしない
- [ ] アプリアイコンが 48 dp でも何のアプリか分かり、丸・角丸に切り抜かれても図柄が欠けない。モノクロ版がある（`references/design.md` の「アイコン」）
- [ ] 押した状態で要素の大きさが変わって周りがずれない
- [ ] 戻るボタンと戻るジェスチャーで、どの画面からも前に戻れる
- [ ] 「アニメーションを削除」をオンにしても使える（`adb shell settings put global animator_duration_scale 0`、戻すときは `1`）

### Fire TV

- [ ] 十字キーだけで全画面のすべての操作要素に届き、フォーカスがどこにあるか離れても分かる
- [ ] フォーカスが画面外や見えない要素に行かない。戻るボタンで前の画面に戻れる
- [ ] 画面を開いたときの最初のフォーカスが、いま選んでいるもの（選択中の地方・今日の日付・再生中の項目など）に当たる。先頭の項目ではない
- [ ] 一覧から中へ入って戻ると、入る前の項目にフォーカスが戻る。開き直しても勝手に中へ入らない
- [ ] 行や一覧の端で左右（上下）を押しても、思わぬ所（タブ・メニュー）へ飛ばない。端で止まるか、決めた所へ移る
- [ ] 押したボタンが消える・一覧から項目が消えるとき、フォーカスが近くの要素へ移る（行き先が無くならない）
- [ ] 決定の長押しで、同じ操作が繰り返されない（必要な所だけ繰り返す）
- [ ] 数百件の一覧や番組表を開いても固まらない。見えている範囲だけを組み立てる
- [ ] 画面の端の 48 dp（左右）・27 dp（上下）の内側に内容が収まる
- [ ] 2〜3 m 離れて文字が読める
- [ ] 一覧やメニューを速く上下しても固まらない（12 章の測り方で、遅れたコマの割合を控える）

## 12. リリース版を小さく・軽くする

### 最初から入れる

- release のビルドで R8（コードの縮小と最適化）とリソースの縮小を有効にする。Compose は最適化が無いと目に見えて遅い

```kotlin
buildTypes {
    release {
        isMinifyEnabled = true
        isShrinkResources = true
        proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
    }
}
```

- アイコンは `material-icons-core` だけを使う。`material-icons-extended` は全アイコンが入るので、縮小しないビルド（debug・R8 を切った release）が数十 MB になり、ビルドも遅くなる（car-log では R8 なしの release が約 50 MB だった）。core に無いものは `res/drawable` にベクターで置く
- Play ストアを通さず adb や Release の APK で入れるので、`androidx.profileinstaller:profileinstaller` が入っていることを確かめる（Compose・activity を使っていれば間接的に入っていることが多い。`./gradlew :app:dependencies --configuration releaseRuntimeClasspath` で探し、無ければ足す）。ライブラリに入っている Baseline Profile（起動直後から速く動かすための事前コンパイルの指定）が使われるようになる
- リフレクションで作るクラス（シリアライズ、WorkManager の Worker、Room など）は、ライブラリが持つ keep 規則で足りることが多い。足りなければ `proguard-rules.pro` に書く。足したら、縮小した release の APK をエミュレーター（使い捨ての鍵で署名）で動かし、保存・読み込み・通知・書き出しと読み込みが動くことを確かめる
- CI では `:app:minifyReleaseWithR8` を通し、縮小の失敗を早く見つける。Release には APK と一緒に R8 の対応表（`app/build/outputs/mapping/release/mapping.txt` を `<app>-vX.Y.Z-mapping.txt` にしたもの）を付け、release のクラッシュのスタックトレースを読み解けるようにする（`references/release.md` の 3 章）
- 版ごとに APK の大きさを控え、大きく増えたら原因（依存ライブラリ・画像）を確かめる

### 画面のスレッドで重い処理をしない

- 通信の応答（XML・JSON）の解析、大きな一覧の並べ替えや照らし合わせ、ファイルの読み書きは画面のスレッドの外（`Dispatchers.Default`・`Dispatchers.IO`）で行う。ViewModel やリポジトリのスコープが `Dispatchers.Main` のままだと、そこで動く
- 正規表現・日付の書式などは 1 度だけ作って使い回す。項目ごとに作り直すとゴミ集め（GC）が増え、Fire TV では目に見えて固まる
- リモコンで速く上下するメニューは、選択の表示だけをすぐ動かし、右側の中身の組み立ては止まってから（0.2 秒ほど後に）行う

### 測る

推測で直さず、実機（とくに Fire TV）で直す前と後を測って PR に数値を書く。

```powershell
adb shell dumpsys gfxinfo <パッケージ名> reset
adb shell dumpsys gfxinfo <パッケージ名>
adb logcat -d | Select-String "Skipped|Davey"
```

- `gfxinfo` は reset のあと実際に操作してから読む。`Janky frames`（遅れたコマの割合）と 90・99 パーセンタイルの描画時間を控える
- logcat の `Skipped N frames`・`Davey! duration=` は、画面のスレッドが止まった印
