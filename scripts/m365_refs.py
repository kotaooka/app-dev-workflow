import re
import sys
from pathlib import Path

FILES = ["spec", "design", "plan", "testing", "debug", "web"]

EDITS = {
    "spec": [
        (
            "7. **配布**：自分だけか、他人にも配るか。リポジトリ名。業務のデータ（勤め先・取引先の名前、品番・図番、検査や不良の記録、社内のシステムの名前や URL など）を扱うか。扱う、または扱うかもしれないなら、リポジトリを非公開にし、外部への送信は既定で行わない。",
            "7. **配布**：自分だけか、他人にも配るか。",
        ),
        ("ここまでの答えから Claude が候補を 2〜3 案に絞り", "ここまでの答えから候補を 2〜3 案に絞り"),
        (
            "（Web フォントを読み込むか、同梱するフォントを `@font-face` で当てる）",
            "（埋め込む書体を `@font-face` で当てる）",
        ),
        (
            "重さも添える（Web は読み込むフォントの容量、",
            "重さも添える（Web は埋め込むフォントの容量、",
        ),
        (
            "- モックアップと計画は `design/` に置き（リポジトリがまだ無ければ作業ディレクトリに置き、作業用ブランチの最初のコミットで入れる）、",
            "- モックアップと計画は作業フォルダの `design/` に置いてもらい、",
        ),
        (
            "リポジトリに `SPEC.md` を書き（リポジトリが無ければ作業ディレクトリに置き、`design/` と一緒に作業用ブランチの最初のコミットで入れる）、",
            "`SPEC.md` を書いて作業フォルダに置いてもらい、",
        ),
    ],
    "design": [
        ("### 候補（Google Fonts、いずれも OFL）", "### 候補（いずれも OFL）"),
        ("（同じ PC にあるほかのリポジトリの `design/` など）", "（同じ作業フォルダにある前の道具の `design/` など）"),
        (
            """- 和文の Web フォントは容量が大きい。Google Fonts の配信は文字の範囲ごとにファイルを分けていて、ページで使う文字の分だけが読み込まれるので、和文は Google Fonts から読み込むのを基本にする（`display=swap`、`<link rel="preconnect">` を付ける）。使う太さだけを指定する
- オフラインで使うアプリは、サービスワーカーでフォントの応答を保存して、通信が無いときも同じ字体で出す
- 和文の Web フォントを使うときは、自動検査を `--no-font-budget` で実行する（フォントの容量は別に表示される）。欧文だけなら通常の基準（2 ファイル・100 KiB まで）を守る
- 欧文だけの書体は、使う太さの woff2 をリポジトリに置いてもよい
- フォントを外部から読み込むことと、その理由を README に書く（SKILL.md の既定の「外部への送信」）。ライセンス（OFL）も README に書く""",
            """- 書体もライブラリも外部（CDN・フォントの配信サービス）から読み込まない。社内のプロキシで止まることがある
- 書体は、埋め込める書体（OFL）を HTML の中に埋め込む（`@font-face` の `src` に data URL）か、Windows に入っている書体（BIZ UDPGothic・Yu Gothic UI・Meiryo など）を使う
- 和文の書体は 1 つの太さで数 MB になる。埋め込むときは使う字に絞り、太さも 1〜2 に絞る
- Windows の書体はサンドボックスに無く、同じ字体で描けない。その書体の候補の見本は、利用者に HTML を開いてスクリーンショットを貼ってもらう
- 埋め込んだ書体の名前とライセンス（OFL）を README に書く""",
        ),
    ],
    "plan": [
        ("このリポジトリを初めて見る人", "この道具を初めて見る人"),
        ("（次のセッションの Claude を含む）", "（次のチャットの Copilot を含む）"),
        (
            "`docs/plans/YYYY-MM-DD-<機能名>.md`。作業用ブランチでコミットし、PR に含める。",
            "作業フォルダの `docs/plans/YYYY-MM-DD-<機能名>.md`。ファイルとして渡し、利用者に置いてもらう。",
        ),
        ("PR の説明に同じ内容", "チャットで同じ内容"),
        ("外部への送信は Google Fonts の読み込みだけ", "外部への送信は行わない"),
        ("- [ ] コミット：「タイマー：残り時間の計算」", "- [ ] 変更履歴に書く：「タイマー：残り時間の計算」"),
        ("チェックを付けてコミットする。", "チェックを付ける。"),
        ("見直しの途中で見つけた不具合は、その場で直さず Issue にする", "見直しの途中で見つけた不具合は、その場で直さず報告に書く"),
        ("（変更の履歴に何度も出るファイル、次に変える予定の所）", "（何度も直してきた所、次に変える予定の所）"),
        (
            "- 選ばれなかった候補のうち、判断の記録の条件（`references/setup.md` の「決めたことを残す」）にそろうもの（例：「この部品は分けたままにする。〇〇のため」）は `docs/adr/` に書く。次に見直すとき、同じ提案を繰り返さないため\n",
            "- 選ばれなかった候補のうち、理由が次に見直すときにも効くもの（例：「この部品は分けたままにする。〇〇のため」）は、報告と変更履歴に書く。次に見直すとき、同じ提案を繰り返さないため\n",
        ),
        (
            "- 「（並行可）」の作業は、サブエージェントが使える環境なら 1 作業ずつ任せて同時に進めてよい（SKILL.md の「並行して進める」）。テストを先に書く決まりは同じで、失敗したときと通ったときの出力を返させる。子は計画書を書き換えない。worktree を分けたときは、子にその worktree の一時ブランチへ作業 1 つ ＝ 1 コミットで入れさせ（push はさせない）、親が作業用ブランチに `git cherry-pick` で取り込む。worktree を分けなかったときは、親が作業ごとに変えたファイルを分けてコミットする。全部を取り込んだら、親が全テストを通して計画書にチェックを付ける\n",
            "",
        ),
    ],
    "testing": [
        (
            "結果がたまに変わるテストは、CI やマージ後のリリースを止め、本当の失敗を見逃す原因になる。",
            "結果がたまに変わるテストは、確かめた結果を信用できなくし、本当の失敗を見逃す原因になる。",
        ),
        ("直すまでは、そのことを PR に書く", "直すまでは、そのことを報告に書く"),
        (
            "- Android は、Claude がユーザーの PC 上で動いていて実機が adb でつながるなら、実機（profile の手持ちの端末）でも確かめる。エミュレーターでは分からない画面サイズ・リモコン・回線断の挙動を見るため。手順と注意は `references/android.md` の「実機で確かめる」\n",
            "",
        ),
        ("改行は CRLF。`.gitattributes` で `*.bat text eol=crlf` にする", "改行は CRLF にする。渡す前に、改行が CRLF になっていることを確かめる"),
        ('期待値に触れない直し（名前の誤字、テストの準備の誤り）は直してよく、PR に書く。ユーザーと合意した仕様の変更に合わせて期待値を直すのもよく、直したテストを PR に書く', '期待値に触れない直し（名前の誤字、テストの準備の誤り）は直してよく、報告に書く。ユーザーと合意した仕様の変更に合わせて期待値を直すのもよく、直したテストを報告に書く'),
        (
            '- **Lint** を通す。重複した定義・未使用の変数・未定義の名前など、AI が書いたコードに混じりやすい誤りを機械で見つけるため\n  - 入れ方：新規作成では最初のコミットで下の表の linter を入れる。公開リポジトリでは PR の CI に Lint の段も入れる。非公開リポジトリは PR の CI をテストだけにする決まりなので（`references/release.md` の 3 章）、CI には入れず PR の前に手元で走らせる。linter の無い既存のリポジトリでは、ほかの最初に入れるファイルと同じく、足すことを提案する（`references/setup.md` の「最初に入れるファイル」）。断られたら `CLAUDE.md` の確かめ方に「Lint は使わない」と書き、次から聞かず、Lint を飛ばす\n  - 規則は各 linter の推奨（既定）のまま始める。規則を外すときは、外す規則と理由を PR に書く\n  - 合否：自分が足した・変えたコードに出た指摘は、重さ（エラー・警告など）に関わらず残さない。コンパイルする言語（Kotlin・C#・Rust・Go など）では、コンパイラの警告も指摘に数える。誤検出などで残すときは、その箇所だけで規則を外し、理由を PR に書く\n  - 元からある指摘：作業前に Lint を走らせて件数を控える（SKILL.md の 2 章）。元からある指摘はユーザーに伝えて 1 つの Issue（改善）にまとめて起票し、直すのは頼まれた場合だけ。自分の分は、変えたファイルの指摘を作業前と比べて見分ける\n  - 既存のリポジトリに linter を足すとき：元からある指摘の件数をユーザーに伝え、直すか固定するかを選んでもらう。直すなら、その作業とは別の PR にする。固定は、Android Lint なら `android { lint { baseline = file("lint-baseline.xml") } }` を書いて `./gradlew lintDebug -Dlint.baselines.continue=true` を走らせると、その時点の指摘が `lint-baseline.xml` に入る。ESLint なら `npx eslint . --suppress-all`（v9.24 以降）で `eslint-suppressions.json` に入る。どちらもそのファイルをコミットする。固定の仕組みが無い linter で公開リポジトリの CI に Lint の段を入れるのは、元からある指摘を直し終えてからにする（直す前に入れると CI が落ち続ける）\n\n  | 技術 | linter | コマンド | 入れ方 |\n  |---|---|---|---|\n  | Python | ruff | `ruff check .` | `uvx ruff check .` なら入れずに動く |\n  | JavaScript・TypeScript（Tauri の画面を含む） | ESLint（`@eslint/js` の recommended。TypeScript は typescript-eslint も） | `npx eslint .` | `npm i -D eslint @eslint/js globals` と `eslint.config.mjs`。ブラウザで動くコードは `languageOptions.globals` に `globals.browser` を入れ、Node で動くスクリプト（ビルドや検査の `.mjs` など）は `files` でそのファイルを指して `globals.node` を入れる（入れないと `document`・`process` などが未定義と出る） |\n  | Android（Kotlin・Java） | Android Lint | `./gradlew lintDebug` | Android Gradle Plugin に入っている |\n  | Kotlin（Android 以外：Compose Desktop・KMP） | detekt | `./gradlew detekt` | Gradle のプラグイン。プラグインの ID と版は detekt.dev で確かめる（1.x と 2.x で ID が違う） |\n  | Flutter（Dart） | flutter_lints | `flutter analyze` | `flutter create` で作ると入っている |\n  | Rust（Tauri を含む） | Clippy | `cargo clippy` | rustup の既定の構成で入る |\n  | .NET（C#） | SDK の .NET アナライザー | `dotnet build`（警告を見る） | .NET 5 以降を対象にした SDK 形式のプロジェクトで、既定で有効 |\n  | Go | go vet | `go vet ./...` | Go に入っている |\n  | PowerShell | PSScriptAnalyzer | `Invoke-ScriptAnalyzer -Path . -Recurse` | `Install-Module -Name PSScriptAnalyzer` |\n  | シェルスクリプト | ShellCheck | `shellcheck` に対象の `.sh` を渡す | Windows は `winget install --id koalaman.shellcheck` |\n\n',
            '- **Lint** を通す。重複した定義・未使用の変数・未定義の名前など、AI が書いたコードに混じりやすい誤りを機械で見つけるため。Python のコードは、使える環境なら `ruff check .` を規則は既定のまま通す。自分が書いた・変えたコードに出た指摘は、重さ（エラー・警告など）に関わらず残さない。誤検出などで残すときは、その箇所だけで規則を外し、理由を報告に書く\n',
        ),
        ("マージするかはリリース前の確認でユーザーに決めてもらう", "渡すかは渡す前の確認で利用者に決めてもらう"),
        (
            "- 表示されるバージョン番号がリリースする番号と一致し、リポジトリへのリンクが開けることを確かめる",
            "- 表示される版番号が、渡す版の番号と一致することを確かめる",
        ),
        (
            "- 未確認のものがあるままマージするときは、Issue（ラベル「要確認」）を 1 つ作り、確かめる項目をチェックリストにする（何を・どの端末で・どう確かめるか、PR のリンク）。そのリポジトリで次に作業を始めるときに「要確認」の Issue を見て、確かめられるものは確かめて閉じる",
            "- 未確認のものがあるまま渡すときは、確かめる項目（何を・どの PC で・どう確かめるか）を README の変更履歴に「要確認」として書く。次にその道具を直すときに見て、確かめられるものは確かめて消す",
        ),
        ("英語版の Windows（GitHub Actions の `windows-latest` もこれ。コードページは 1252）", "英語版の Windows（コードページは 1252）"),
        (
            "- **CI**：Windows で動くものは、`windows-latest` で、PowerShell なら 5.1（`shell: powershell`）と 7（`shell: pwsh`）の両方でテストする。英語版の環境の一部は手元でも再現できる：",
            "- **英語版の環境を手元で再現する**：PowerShell のスクリプトは 5.1 と 7 の両方で確かめる。英語版の環境の一部は手元でも再現できる：",
        ),
        (
            "ファイルの既定の文字コードまでは再現できないので、CI の `windows-latest` で確かめる",
            "ファイルの既定の文字コードまでは再現できないので、文字コードは常に明示する",
        ),
    ],
    "debug": [
        (
            "0. **Issue**：Issue が無ければ不具合のテンプレートで起票する。修正のコミットに `Fixes #番号` を付ける。作業前に既存のテストを通しておく（`references/setup.md`）",
            "0. **準備**：直すファイルのバックアップを取り、既存のテストを通しておく",
        ),
        (
            "   - 正しかった版と比べられるなら、`git bisect run` で自動で二分探索する",
            "   - 正しかった版（バックアップや前の版）と比べられるなら、同じ入力で結果を比べ、違いの出る変更を半分ずつに絞る",
        ),
    ],
    "web": [
        (
            "和文は Google Fonts から読み込み、オフライン用にサービスワーカーで保存する）",
            "書体は HTML に埋め込むか Windows の書体を使い、外部から読み込まない）",
        ),
        (
            "- フッターにバージョン番号と GitHub リポジトリへのリンクを置く。番号は `version.js`（`export const VERSION = \"1.2.0\";`）の 1 か所だけに書き、リリースのときは PR の中でこの番号を上げる。公開リポジトリはマージ、非公開リポジトリはタグの push で、release workflow がこの番号を読み、その Release が無ければ作る（`references/release.md` の 1 章）。サービスワーカーでキャッシュするアプリは、この番号をキャッシュ名にも使うと更新が確実に反映される",
            "- フッターに版番号を置く。番号は HTML の中の 1 か所（`const VERSION = \"1.2.0\";`）だけに書き、直すたびに上げて変更履歴に書く",
        ),
        ("直さないものは理由を PR に書く", "直さないものは理由を報告に書く"),
        (
            "。最後の入力値やテーマを `localStorage` に残すだけなら、SKILL.md の「データを保存する」には当たらない（書き出し・読み込みは要らず、小さな新規作成の条件も外れない）。利用者が記録をためるものは当たる",
            "",
        ),
        (
            "- 和文の Web フォント（Google Fonts の日本語フォントなど、多数のファイルに分かれるもの）を使う場合は `--no-font-budget` を付ける。フォントの基準を外し、転送量の合計からもフォントを除く（フォントの数と容量は別に表示される）\n",
            "",
        ),
    ],
}

FORBIDDEN = [
    r"GitHub",
    r"Google Fonts",
    r"fonts\.googleapis",
    r"fonts\.gstatic",
    r"(?<![A-Za-z])PR(?![A-Za-z])",
    r"(?<![A-Za-z])Issue(?![A-Za-z])",
    r"プルリク",
    r"ブランチ",
    r"コミット",
    r"マージ",
    r"リポジトリ",
    r"(?<![A-Za-z])CI(?![A-Za-z])",
    r"(?<![A-Za-z])Release(?![A-Za-z])",
    r"git ",
    r"\.git[a-z]",
    r"Claude",
]


def forbidden_hits(name, text):
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        for pat in FORBIDDEN:
            if re.search(pat, line):
                hits.append(f"{name}:{i}: {pat}: {line.strip()[:80]}")
    return hits


def transform(src_root, dest):
    errors = []
    dest.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        text = (src_root / "references" / f"{name}.md").read_text(encoding="utf-8")
        for old, new in EDITS.get(name, []):
            count = text.count(old)
            if count != 1:
                errors.append(f"references/{name}.md: expected 1 match, found {count}: {old[:60]}")
                continue
            text = text.replace(old, new)
        errors += forbidden_hits(f"references/{name}.md (M365)", text)
        (dest / f"{name}.md").write_text(text, encoding="utf-8")
    return errors


def main():
    if len(sys.argv) != 3:
        print("usage: m365_refs.py <repo root> <output references dir>", file=sys.stderr)
        sys.exit(2)
    errors = transform(Path(sys.argv[1]), Path(sys.argv[2]))
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
