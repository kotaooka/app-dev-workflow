# PowerShell でファイルを読み書きする

Copilot は利用者の PC のファイルに直接触れない。そこで、Copilot が PowerShell のコードを出し、利用者が PowerShell に貼り付けて実行し、出力を Copilot に貼り返す。読むときも書き換えるときもこの形で行う。

## 最初にプロジェクトのフォルダを決める

最初に、作業するフォルダ（既存のプロジェクトのフォルダか、新しく作る場所）を利用者に決めてもらい、そのフォルダで PowerShell を開いてもらう。

- エクスプローラーでフォルダを右クリック →「ターミナルで開く」（Windows 11）。または PowerShell で `Set-Location -LiteralPath '<フォルダ>'`
- 新しく作るときは、利用者が作ったフォルダで開いてもらう
- フォルダの絶対パスを Copilot に教えてもらう必要はない（ユーザー名や会社名が入りやすいため）。以後のコードはすべて、今いるフォルダからの相対パスで書く
- PowerShell の画面を閉じたら、もう一度そのフォルダで開いてもらう。別のフォルダで実行すると、書き換えるコードは対象のファイルが無いことで止まる

## 最初に環境を確かめる

初めて使うときに 1 回だけ実行してもらう。利用者名やパスは出さない。制約付き言語モードでも動くように、コマンドレットだけで書いてある。

```powershell
$ErrorActionPreference = 'Continue'
'今のフォルダ: ' + (Split-Path -Leaf (Get-Location).Path) + '（ファイル ' + @(Get-ChildItem -File -ErrorAction SilentlyContinue).Count + ' 個）'
'PowerShell: ' + $PSVersionTable.PSVersion
'言語モード: ' + $ExecutionContext.SessionState.LanguageMode
'実行ポリシー: ' + (Get-ExecutionPolicy)
$c2r = Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Office\ClickToRun\Configuration' -ErrorAction SilentlyContinue
if ($c2r) { 'Office: ' + $c2r.VersionToReport + ' ' + $c2r.ProductReleaseIds } else { 'Office: 確認できません（クイック実行版ではない可能性）' }
try {
    $excel = New-Object -ComObject Excel.Application
    'Excel の自動操作: できる（Excel ' + $excel.Version + '）'
    $excel.Quit()
} catch { 'Excel の自動操作: できない（' + $_.Exception.Message + '）' }
foreach ($cmd in 'py', 'python') {
    if (Get-Command $cmd -ErrorAction SilentlyContinue) { $cmd + ': ' + (& $cmd --version 2>&1) } else { $cmd + ': 見つかりません' }
}
```

結果から次のように決める。

| 結果 | 使う方法 |
|---|---|
| 言語モードが `FullLanguage` | 下のひな形をそのまま使う |
| 言語モードが `ConstrainedLanguage` | 「制約付き言語モードのとき」のひな形を使う。Excel の自動操作（COM）はできないので、Excel の現物は利用者に VBE のエクスポートや「名前を付けて保存」で書き出してもらってから読む |
| PowerShell が開けない・実行できない | 手作業にする：利用者にファイルをメモ帳で開いて中身を貼ってもらい、Copilot は直した全文をダウンロードできるファイルで渡す |
| Excel の自動操作ができない | Excel の構成は、利用者にスクリーンショットと数式の貼り付け（数式の表示：Ctrl + `）で教えてもらう |
| Python が見つからない | Python で作る案を外す（`references/python.md` の最初の確認へ） |

## 決まり

- **最初に版を確かめる**：`$PSVersionTable.PSVersion` を実行してもらう。会社の PC は Windows PowerShell 5.1 のことが多いので、確かめるまでは 5.1 でも 7 でも動く書き方にする
- **貼り付けて実行する**：コードはファイルに保存させず、PowerShell の画面に貼り付けて実行してもらう（実行ポリシーで止められにくい）。会社の制限（実行ポリシー・制約付き言語モード・Excel の自動操作の禁止）で動かなければ、エラーの全文を貼ってもらい、別の方法を考える
- **コードの前に 1〜3 行で説明する**：何を読む・何を書き換える・何は変えないか。書き換えるコードは、読むだけのコードと分けて出す
- **読むのが先**：既存のファイルは、まず読むだけのコードで現物を確かめる。推測で書き換えない
- **書き換える前に必ずバックアップ**：同じフォルダに `<名前>.bak-<日時>` を作り、作れなければ書き換えない。書き換えた後は読み直して確かめ、戻し方（バックアップから戻すコード）も一緒に示す
- **消さない**：ファイルやフォルダを消すコード、外部からダウンロードして実行するコードは出さない
- **パスはフォルダからの相対**：対象はプロジェクトのフォルダからの相対パスで書き、コードの先頭の変数にまとめる。.NET の呼び出し（`[System.IO.File]` など）は PowerShell の今のフォルダを基準にしないので、`Join-Path (Get-Location).Path '<相対パス>'` で絶対パスに直してから渡す。`-LiteralPath` を使う（`[` などを含む名前で誤動作しないように）
- **書き換える前にフォルダを確かめる**：対象のファイルが今のフォルダに無ければ、何もせずに止める。出力にはフォルダやファイルの名前だけを出し、絶対パスは出さない
- **エラーで止める**：`$ErrorActionPreference = 'Stop'` にし、`try` / `catch` でエラーの内容を表示する。途中まで書き換えたまま終わらないようにする
- **出力を抑える**：長いファイルは行数を区切って表示するか、`Set-Clipboard` でクリップボードに入れて貼ってもらう。社外秘のデータが含まれる場合は、列名と数行だけ・値を伏せた形で出す。利用者には、貼る前に中身を確かめるよう伝える
- **文字コードを明示する**：UTF-8 か Shift_JIS（コードページ 932）かを決めて読み書きする。VBA のモジュール（`.bas`）と Excel で開く日本語の CSV は Shift_JIS、Python・HTML・Markdown は UTF-8（BOM なし）を既定にする

## ひな形

コードの中にはコメントを書かない。説明はコードの前の文章に書く。

### テキストのファイルを読む

```powershell
$Path = Join-Path (Get-Location).Path 'main.py'
$Encoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Stop'
try {
    $lines = [System.IO.File]::ReadAllLines($Path, $Encoding)
    "=== $([System.IO.Path]::GetFileName($Path)) ($($lines.Count) 行) ==="
    for ($i = 0; $i -lt $lines.Count; $i++) { '{0,4}: {1}' -f ($i + 1), $lines[$i] }
    '=== ここまで ==='
} catch { "エラー: $($_.Exception.Message)" }
```

Shift_JIS のファイルは `$Encoding = [System.Text.Encoding]::GetEncoding(932)` にする。

### フォルダの構成を見る

```powershell
$Root = (Get-Location).Path
$ErrorActionPreference = 'Stop'
try {
    Get-ChildItem -LiteralPath $Root -Recurse -File |
        ForEach-Object { '{0}  {1:N0} B  {2:yyyy-MM-dd HH:mm}' -f $_.FullName.Substring($Root.Length).TrimStart('\'), $_.Length, $_.LastWriteTime }
} catch { "エラー: $($_.Exception.Message)" }
```

パスはフォルダからの相対で出す（利用者名を含むパスをチャットに出さないため）。

### Excel のブックの構成と数式を読む

Excel を画面に出さずに読み取り専用で開き、シート・使っている範囲・テーブル・名前・数式・Power Query の中身を出す。セルの値は出さない（数式と構成だけ）。

```powershell
$Path = Join-Path (Get-Location).Path '集計.xlsx'
$MaxFormulas = 200
$ErrorActionPreference = 'Stop'
$excel = $null; $wb = $null
try {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    $wb = $excel.Workbooks.Open($Path, 0, $true)
    foreach ($ws in $wb.Worksheets) {
        "=== シート: $($ws.Name)  範囲: $($ws.UsedRange.Address(0,0)) ==="
        foreach ($lo in $ws.ListObjects) { "テーブル: $($lo.Name)  $($lo.Range.Address(0,0))" }
        $n = 0
        foreach ($c in $ws.UsedRange.Cells) {
            if ($c.HasFormula) {
                $f = try { $c.Formula2 } catch { $c.Formula }
                '{0}: {1}' -f $c.Address(0,0), $f
                $n++
                if ($n -ge $MaxFormulas) { '(数式が多いので省略)'; break }
            }
        }
    }
    foreach ($nm in $wb.Names) { "名前: $($nm.Name) = $($nm.RefersTo)" }
    foreach ($q in $wb.Queries) { "=== Power Query: $($q.Name) ==="; $q.Formula }
} catch { "エラー: $($_.Exception.Message)" }
finally {
    if ($wb) { $wb.Close($false) }
    if ($excel) { $excel.Quit(); [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel) }
}
```

- `Formula2` は Microsoft 365 と Excel 2021 以降の書き方（動的配列）。それより前の版では `Formula` を使う
- 同じセルの数式をコピーしたような大きな表では、出力が長くなる。`$MaxFormulas` で区切り、必要なら範囲を絞る
- 値の例が要るときは、列名と先頭の数行だけを出すコードを別に出す（社外秘なら伏せる）
- VBA のコードは、VBE の「ファイルのエクスポート」で `.bas` に書き出してもらい、上の「テキストのファイルを読む」（Shift_JIS）で読む。VBA のプロジェクトを外から操作する設定（「VBA プロジェクト オブジェクト モデルへのアクセスを信頼する」）は、会社の方針で禁止されていることが多いので頼らない

### テキストのファイルを書き換える（バックアップつき）

ファイル全体を新しい中身に置き換える。中身は単一引用符のヒアストリング（`@'` 〜 `'@`）に入れる（`$` や `` ` `` が展開されないように）。中身の行頭に `'@` がある場合は使えないので、分けて書く。

```powershell
$Path = Join-Path (Get-Location).Path 'main.py'
$Encoding = New-Object System.Text.UTF8Encoding($false)
$Content = @'
（ここに新しい中身）
'@
$ErrorActionPreference = 'Stop'
try {
    if (-not (Test-Path -LiteralPath $Path)) { throw "このフォルダに $(Split-Path -Leaf $Path) がありません（今のフォルダ: $(Split-Path -Leaf (Get-Location).Path)）" }
    $backup = '{0}.bak-{1:yyyyMMdd-HHmmss}' -f $Path, (Get-Date)
    Copy-Item -LiteralPath $Path -Destination $backup
    $text = $Content -replace "`r?`n", "`r`n"
    if (-not $text.EndsWith("`r`n")) { $text += "`r`n" }
    [System.IO.File]::WriteAllText($Path, $text, $Encoding)
    $check = [System.IO.File]::ReadAllText($Path, $Encoding)
    "書き換えました: $(Split-Path -Leaf $Path)"
    "バックアップ: $(Split-Path -Leaf $backup)"
    "行数: $(($check -split "`r`n").Count)  文字数: $($check.Length)"
} catch { "エラー（書き換えていない可能性があります）: $($_.Exception.Message)" }
```

- 新しく作るファイルは、`Test-Path` の確認とバックアップを外し、既にあるときは止める形にする
- 戻すときは `Copy-Item -LiteralPath $backup -Destination $Path -Force`

### Excel のブックを書き換える

数式やセルを書き換えるときは、COM でブックを開いて変更し、バックアップを取ってから保存する。ブックを利用者が開いていると失敗するので、先に閉じてもらう。マクロ入りのブック（`.xlsm`）は形式を変えずに保存する。

- 大きな作り直しは、サンドボックスで新しい xlsx を作って渡し、利用者に差し替えてもらう方が安全なことが多い。どちらにするかは、変更の量と既存のブックの作り込み（書式・マクロ・外部の接続）で決め、利用者に示す
- VBA のコードは `.bas`（Shift_JIS）として書き出すコードを出し、VBE の「ファイルのインポート」で取り込んでもらう。同じ名前のモジュールは先に削除してもらう

## 制約付き言語モードのとき

.NET の呼び出しと COM が使えないので、コマンドレットだけで読み書きする。

```powershell
$Path = Join-Path (Get-Location).Path 'main.py'
$lines = Get-Content -LiteralPath $Path -Encoding UTF8
"=== $(Split-Path -Leaf $Path) ($($lines.Count) 行) ==="
$i = 0
foreach ($line in $lines) { $i++; '{0,4}: {1}' -f $i, $line }
'=== ここまで ==='
```

```powershell
$Path = Join-Path (Get-Location).Path 'main.py'
if (-not (Test-Path -LiteralPath $Path)) { throw "このフォルダに main.py がありません: $(Split-Path -Leaf (Get-Location).Path)" }
$Content = @'
（ここに新しい中身）
'@
$backup = '{0}.bak-{1}' -f $Path, (Get-Date -Format 'yyyyMMdd-HHmmss')
Copy-Item -LiteralPath $Path -Destination $backup
Set-Content -LiteralPath $Path -Value $Content -Encoding UTF8
"書き換えました。バックアップ: $(Split-Path -Leaf $backup)"
```

- Windows PowerShell 5.1 の `-Encoding UTF8` は BOM つきで書く（Python・HTML は BOM つきでも動く）。BOM を付けたくないファイルは、Copilot が作ってダウンロードで渡す
- Shift_JIS のファイルは、5.1 では `-Encoding Default`、7 では `-Encoding 932` にする

## ウイルス対策に止められたとき

Excel の自動操作（COM）や長いコードが止められたら、エラーの全文を貼ってもらう。回避の工夫はせず、手作業か、新しいファイルをダウンロードで渡して差し替える方法に切り替える。

## 出力を受け取ったら

- 貼られた出力が途中で切れていないか（「ここまで」の印、行数）を確かめる。切れていたら、範囲を分けて読むコードを出す
- エラーが出たら、原因を推測で決めつけず、エラーの全文から確かめる手段を 1 つ出す
