# 技術スタックの決め方

技術は決め打ちしない。アプリごとに、動かす環境・配布の方法・データ・端末の制約から候補を 2〜3 案に絞り、得失を比べて推奨を示し、ユーザーに選んでもらう。小さな新規作成（SKILL.md の 0 章）は推奨の 1 案と理由を示し、異論が無ければそれで進む。決めた理由は仕様書に残す。

## 決め方

1. **条件を並べる**（インタビューの答えから）
   - 動かす環境：スマホ・Fire TV・Windows・Mac・ブラウザ・サーバー・コマンドライン。1 つか複数か
   - 配布：GitHub Pages、APK を adb で入れる、インストーラー（MSI など）、ストア、自分の PC だけ
   - オフラインで使うか、データをどこに置くか、外部の API や端末の機能（カメラ・通知・Bluetooth・ファイル）を使うか
   - 端末の制約：Fire TV は Google Play 開発者サービスが無い、手持ちの一番古い端末の API レベル（profile）
   - 規模と寿命：一度きりか、長く直し続けるか
2. **候補を 2〜3 案に絞る**：下の表を出発点にする。表に無い技術を選んでもよい
3. **比べる観点**
   - 条件をすべて満たせるか（満たせない案は落とす）
   - ユーザーの既存のリポジトリと同じ技術なら、作りや部品を流用できる
   - Claude が動いている環境でビルド・テスト・画面の確認まで回せるか（Linux のコンテナで動かせない部分はユーザーの PC が要る）
   - テストの書きやすさ、依存の多さ（多いほど更新と脆弱性の手間が増える）、配布物の大きさ、起動の速さ
   - 長く使われていて、資料と更新が続いているか。ライセンス
4. **示す**：案ごとに「向いている点・弱い点・この条件での手間」を 1〜2 行で並べ、推奨とその理由を書く。インタビューの最後（機能と動線の案の前）に選んでもらう
5. **残す**：仕様書の「技術」に、選んだ案・比べた案・選んだ理由を書く

ユーザーがこだわらないと言った場合は、推奨案で進め、仕様書の「置いた仮定」に書く。

## 候補（出発点）

| 作るもの | 候補 | 向いているとき |
|---|---|---|
| Web の道具（1 画面〜数画面） | 素の HTML/CSS/JS | ビルド不要で GitHub Pages にそのまま置ける。小さな道具 |
| | Vite＋TypeScript（Preact・Svelte・React・Vue など） | 画面と状態が多い、部品を使い回す、型で間違いを減らしたい |
| | PWA（上のどちらかにサービスワーカーと manifest） | オフラインで使う、スマホのホーム画面に置く |
| Android（スマホ・Fire TV） | Kotlin＋Jetpack Compose | 標準の選択。Material 3、テストしやすい |
| | Kotlin＋Views（Leanback など） | Fire TV の十字キー操作を細かく作り込む、既存の Views の資産がある |
| 複数の環境で同じアプリ | Kotlin Multiplatform＋Compose Multiplatform | Android と Windows・Mac（と iOS・Web）。Kotlin の資産を共有したい |
| | Flutter | Android・Windows・Web を 1 つの UI で。Dart を使う |
| | Tauri（Web の UI＋Rust） | Windows・Mac のデスクトップ（と Android・iOS）。配布物を小さくしたい |
| | PWA | ブラウザがあればどこでも動けばよい。端末の機能をあまり使わない |
| Windows のデスクトップ | Compose Desktop（MSI） | Kotlin の資産がある |
| | .NET（WinUI 3・WPF） | Windows の機能と深く連携する |
| | Tauri | 小さな配布物、Web の UI |
| | Python＋PySide6 | 数値計算やデータ処理の道具 |
| コマンドライン・自動化 | Python（uv で依存を管理） | データ処理、手早く作る |
| | PowerShell | Windows の操作の自動化（profile のシェル） |
| | Go | 依存なしの 1 つの実行ファイルで配りたい |
| | Node.js（TypeScript） | Web の技術と部品を共有したい |
| 小さなサーバー・API | Cloudflare Workers | 無料枠で足りる軽い API・中継 |
| | Python（FastAPI）・Node.js | 自分のサーバーや PC で動かす |

## 決めたら

- 技術ごとの手順は、Web は `references/web.md`、Android は `references/android.md`、デスクトップアプリとコマンドラインは `references/desktop-cli.md` を読む。そこに無い技術は、その技術の公式の資料で、テスト・自動リリース・配布の方法を確かめて計画書に書く
- 自動リリース（`references/release.md`）は Android と Web の例なので、別の技術では同じ考え方（版番号は 1 か所。公開リポジトリはマージ、非公開リポジトリはタグの push で Release を作る）で workflow を書く（デスクトップとコマンドラインの配り方は `references/desktop-cli.md` の 6 章）
