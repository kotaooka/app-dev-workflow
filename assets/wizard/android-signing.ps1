param(
    [string]$Repo = "",
    [switch]$DryRun
)

$script:Repo = $Repo
$script:DryRun = $DryRun.IsPresent
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$script:Title = "Android の署名鍵を作って GitHub に登録する"
$script:Total = 6
$script:Index = 0
$script:Summary = [System.Collections.Generic.List[string]]::new()

function Show-Stage([string]$Name) {
    $script:Index++
    if (-not $DryRun) { Clear-Host }
    Write-Host ""
    Write-Host "$script:Title" -ForegroundColor DarkGray
    Write-Host "[$script:Index / $script:Total] $Name" -ForegroundColor Cyan
    Write-Host ""
}

function Show-Text([string]$Text) { Write-Host $Text }

function Show-Step([string]$Text) { Write-Host "  - $Text" -ForegroundColor Yellow }

function Show-Done([string]$Text) {
    Write-Host "  OK: $Text" -ForegroundColor Green
    $script:Summary.Add($Text)
}

function Show-Error([string]$Text) { Write-Host $Text -ForegroundColor Red }

function Show-Note([string]$Text) { Write-Host $Text -ForegroundColor DarkGray }

function Show-Failure([string]$Text) {
    Write-Host ""
    Show-Error "  中止: $Text"
    exit 1
}

function Open-Url([string]$Url) {
    Show-Step "ブラウザで開きます: $Url"
    if ($DryRun) { return }
    if ($IsWindows -or $env:OS -eq "Windows_NT") { Start-Process $Url }
    elseif ($IsMacOS) { & open $Url }
    else { & xdg-open $Url 2>$null }
}

function Ask([string]$Prompt, [string]$Default = "") {
    $suffix = if ($Default) { " [$Default]" } else { "" }
    $value = Read-Host "  $Prompt$suffix"
    if ([string]::IsNullOrWhiteSpace($value)) { $value = $Default }
    return $value.Trim()
}

function Read-Secret([string]$Prompt) {
    while ($true) {
        $first = Read-Host "  $Prompt" -AsSecureString
        $second = Read-Host "  もう一度入力" -AsSecureString
        $a = [System.Net.NetworkCredential]::new("", $first).Password
        $b = [System.Net.NetworkCredential]::new("", $second).Password
        if ($a -and $a -eq $b) { return $a }
        Show-Error "  一致しないか空です。入力し直してください。"
    }
}

function Confirm-Step([string]$Prompt) {
    $answer = Read-Host "  $Prompt (y/N)"
    return $answer -match "^[yY]"
}

function Wait-Step { [void](Read-Host "  Enter で次へ") }

function Run([string]$Display, [scriptblock]$Action) {
    if ($DryRun) {
        Show-Note "  [dry-run] $Display"
        return
    }
    $global:LASTEXITCODE = 0
    & $Action
    if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { Show-Failure "$Display が失敗しました (exit $LASTEXITCODE)" }
}

function Find-Keytool {
    $cmd = Get-Command keytool -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $roots = @($env:ProgramFiles, ${env:ProgramFiles(x86)}, "G:\Program Files", "D:\Program Files") | Where-Object { $_ }
    foreach ($root in $roots) {
        $path = Join-Path $root "Android\Android Studio\jbr\bin\keytool.exe"
        if (Test-Path $path) { return $path }
        $path = Join-Path $root "Android Studio\jbr\bin\keytool.exe"
        if (Test-Path $path) { return $path }
    }
    return ""
}

function Invoke-Wizard {
    Show-Stage "必要な道具を確かめる"
    if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
        Show-Failure "gh が見つかりません。PowerShell で winget install GitHub.cli を実行してから、もう一度実行してください。"
    }
    Show-Done "gh があります"
    $script:Keytool = Find-Keytool
    if (-not $script:Keytool) {
        $script:Keytool = Ask "keytool.exe の場所（Android Studio の jbr\bin の中）"
        if (-not (Test-Path $script:Keytool)) { Show-Failure "keytool が見つかりません: $script:Keytool" }
    }
    Show-Done "keytool: $script:Keytool"

    Show-Stage "GitHub にログインしているか確かめる"
    if (-not $DryRun) {
        & gh auth status *> $null
        if ($LASTEXITCODE -ne 0) {
            Show-Text "ブラウザでログインします。画面の案内に従ってください。"
            & gh auth login --web
            if ($LASTEXITCODE -ne 0) { Show-Failure "ログインできませんでした" }
        }
    }
    Show-Done "GitHub にログイン済み"

    Show-Stage "登録先のリポジトリ"
    $script:Repo = Ask "リポジトリ（owner/name）" $Repo
    if ($script:Repo -notmatch "^[^/\s]+/[^/\s]+$") { Show-Failure "owner/name の形で入力してください: $script:Repo" }
    if (-not $DryRun) {
        & gh repo view $script:Repo --json name *> $null
        if ($LASTEXITCODE -ne 0) { Show-Failure "リポジトリが見つかりません: $script:Repo" }
    }
    Show-Done "リポジトリ: $script:Repo"

    Show-Stage "署名鍵（keystore）"
    $name = ($script:Repo -split "/")[1]
    $defaultPath = Join-Path (Join-Path $HOME "keys") "$name-release.jks"
    $script:Keystore = Ask "keystore の保存先" $defaultPath
    $script:Alias = Ask "鍵の別名（alias）" "release"
    Show-Text ""
    Show-Text "  パスワードは画面に表示されません。忘れると同じアプリとして更新できなくなるので、パスワード管理アプリなどに控えてください。"
    $script:Password = Read-Secret "keystore のパスワード（6 文字以上）"
    if ($script:Password.Length -lt 6) { Show-Failure "パスワードは 6 文字以上にしてください" }
    $script:KeyPassword = $script:Password
    $env:WIZARD_KS_PASS = $script:Password
    $env:WIZARD_KEY_PASS = $script:KeyPassword
    try {
        if (Test-Path $script:Keystore) {
            Show-Step "既にある keystore を使います: $script:Keystore"
            $keySecure = Read-Host "  鍵のパスワード（keystore のパスワードと同じなら何も入れずに Enter）" -AsSecureString
            $keyPlain = [System.Net.NetworkCredential]::new("", $keySecure).Password
            if ($keyPlain) { $script:KeyPassword = $keyPlain }
            $env:WIZARD_KEY_PASS = $script:KeyPassword
            if (-not $DryRun) {
                & $script:Keytool -list -keystore $script:Keystore -storepass:env WIZARD_KS_PASS -alias $script:Alias *> $null
                if ($LASTEXITCODE -ne 0) { Show-Failure "keystore のパスワードか別名が違います" }
                $probe = [System.IO.Path]::GetTempFileName()
                try {
                    & $script:Keytool -certreq -keystore $script:Keystore -storepass:env WIZARD_KS_PASS -alias $script:Alias -keypass:env WIZARD_KEY_PASS -file $probe *> $null
                    if ($LASTEXITCODE -ne 0) { Show-Failure "鍵のパスワードが違います" }
                }
                finally {
                    Remove-Item $probe -ErrorAction SilentlyContinue
                }
            }
            Show-Done "既存の keystore と鍵のパスワードを確認しました"
        }
        else {
            $cn = Ask "証明書に入れる名前（CN）" $env:USERNAME
            $cn = [regex]::Replace($cn, '([\\,=+<>#;"])', '\$1')
            if (-not (Confirm-Step "$script:Keystore に新しい署名鍵を作りますか")) { Show-Failure "作成を取りやめました" }
            if (-not $DryRun) { New-Item -ItemType Directory -Force -Path (Split-Path $script:Keystore) | Out-Null }
            Run "keytool -genkeypair -keystore $script:Keystore -alias $script:Alias" {
                & $script:Keytool -genkeypair -v -keystore $script:Keystore -storetype PKCS12 -keyalg RSA -keysize 2048 -validity 10000 -alias $script:Alias -dname "CN=$cn" -storepass:env WIZARD_KS_PASS -keypass:env WIZARD_KEY_PASS
            }
            Show-Done "署名鍵を作りました: $script:Keystore（必ずバックアップしてください）"
        }

        $script:Sha256 = ""
        if (-not $DryRun) {
            $listing = & $script:Keytool -list -v -keystore $script:Keystore -storepass:env WIZARD_KS_PASS -alias $script:Alias
            $line = $listing | Where-Object { $_ -match "SHA256:" } | Select-Object -First 1
            if ($line) { $script:Sha256 = ($line -replace ".*SHA256:\s*", "").Trim() }
            if (-not $script:Sha256) { Show-Failure "証明書の SHA-256 を読み取れませんでした" }
        }
        else {
            $script:Sha256 = "00:11:22:33"
        }
        Show-Done "証明書の SHA-256: $script:Sha256"
    }
    finally {
        Remove-Item Env:WIZARD_KS_PASS -ErrorAction SilentlyContinue
        Remove-Item Env:WIZARD_KEY_PASS -ErrorAction SilentlyContinue
    }

    Show-Stage "GitHub に登録する"
    Show-Text "  次を $script:Repo に登録します。"
    Show-Step "Secrets: ANDROID_KEYSTORE_BASE64 / ANDROID_KEYSTORE_PASSWORD / ANDROID_KEY_ALIAS / ANDROID_KEY_PASSWORD"
    Show-Step "Variables: SIGNING_CERT_SHA256"
    if (-not (Confirm-Step "登録しますか（同じ名前があれば上書きされます）")) { Show-Failure "登録を取りやめました" }
    $base64 = if ($DryRun) { "" } else { [Convert]::ToBase64String([IO.File]::ReadAllBytes($script:Keystore)) }
    Run "gh secret set ANDROID_KEYSTORE_BASE64" { & gh secret set ANDROID_KEYSTORE_BASE64 --repo $script:Repo --body $base64 }
    Run "gh secret set ANDROID_KEYSTORE_PASSWORD" { & gh secret set ANDROID_KEYSTORE_PASSWORD --repo $script:Repo --body $script:Password }
    Run "gh secret set ANDROID_KEY_PASSWORD" { & gh secret set ANDROID_KEY_PASSWORD --repo $script:Repo --body $script:KeyPassword }
    Run "gh secret set ANDROID_KEY_ALIAS" { & gh secret set ANDROID_KEY_ALIAS --repo $script:Repo --body $script:Alias }
    Run "gh variable set SIGNING_CERT_SHA256" { & gh variable set SIGNING_CERT_SHA256 --repo $script:Repo --body $script:Sha256 }
    $script:Password = $null
    $script:KeyPassword = $null
    Show-Done "Secrets と Variables を登録しました"

    Show-Stage "確認"
    Run "gh secret list" { & gh secret list --repo $script:Repo }
    Run "gh variable list" { & gh variable list --repo $script:Repo }
    Show-Done "登録を確認しました"
}

function Show-Summary {
    Write-Host ""
    Write-Host "完了しました。" -ForegroundColor Green
    foreach ($line in $script:Summary) { Write-Host "  - $line" }
    Write-Host ""
    Write-Host "Claude のチャットに「登録した」と送ってください。パスワードやファイルの中身は送らないでください。"
}

Invoke-Wizard
Show-Summary
