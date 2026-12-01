# Python のスクリプト

## 最初に聞くこと

- PC に Python が入っているか、版は何か（`py --version` か `python --version`）。入っていなければ、会社で入れてよいか
- `pip install` ができるか（社内のプロキシで止められることがある）。できなければ標準ライブラリだけで作る
- 入力と出力のファイルの形（Excel・CSV・テキスト）と置き場所、大きさ

## 作り

- 1 つのフォルダにまとめる：`main.py`（入口）、処理の本体（画面や入出力から切り離した関数）、`tests/`（`unittest`）、`requirements.txt`（使う場合、版を固定）、`README.md`
- 入口は `argparse` で引数を受け、入力と出力のパスを引数か設定ファイルから決める。`C:\Users\<名前>` のようなパスをコードに書かない
- パスは `pathlib` で扱う
- Excel は `openpyxl`（書式を残して読み書き）か `pandas`（表の集計）。日本語の CSV は、Excel で開くなら `utf-8-sig`、相手のシステムが Shift_JIS なら `cp932` を明示する
- 失敗したときは、何が起きたか・どう直すかを表示して終了コード 1 で終わる。途中まで書いた出力ファイルを残さない（一時ファイルに書いてから置き換える）
- 版番号は `__version__` に書き、`--version` で表示する

## 環境

- 仮想環境を作る：`py -m venv .venv`。有効化のスクリプトが実行ポリシーで止められる場合は、有効化せずに `.venv\Scripts\python.exe` を直接使う
- 依存を入れる：`.venv\Scripts\python.exe -m pip install -r requirements.txt`
- 依存の脆弱性：`pip-audit` が使えれば `.venv\Scripts\python.exe -m pip_audit -r requirements.txt`。新しい依存は、本当に必要か・長く更新されているかを確かめてから足す
- 実行の手順は README に、利用者がそのまま貼れる PowerShell のコマンドで書く

## 確かめ方

- 処理の本体は、サンドボックスでダミーのデータを使って `unittest` で確かめる。期待値はコードと別の出典から取る
- サンドボックスに無いパッケージ、社内のファイル・ネットワークを使う部分は、利用者の PC で実行してもらい、出力を貼ってもらう
- 書いたファイルは、`references/powershell-bridge.md` の手順で利用者の PC に置いてもらう（新しいフォルダに作り、既存のファイルを上書きするときはバックアップを取る）
