#!/bin/sh
# Claude Code の PreToolUse フック。取り消しにくい git の操作を、実行の前に止める。
# 止めたときは終了コード 2 で理由を返す（Claude に伝わり、Claude はユーザーに頼む）。
# 改行は LF のままにする（.gitattributes に「*.sh text eol=lf」）。

input=$(cat)
# 見るのは tool_input（実行しようとしているコマンド）の部分だけ
cmd=${input#*\"tool_input\"}

block() {
  echo "止めました：$1。取り消しにくい操作なので、必要ならユーザーに理由を伝えて手元で実行してもらってください。" >&2
  exit 2
}

has() {
  printf '%s' "$cmd" | grep -Eq "$1"
}

has 'git[^|;&]*[[:space:]]push[^|;&]*([[:space:]]--force|[[:space:]]-f([[:space:]"]|$)|[[:space:]]\+[^[:space:]]+)' && block "強制 push（git push --force）"
has 'git[^|;&]*[[:space:]]push[^|;&]*[[:space:]:](main|master)([[:space:]"]|$)' && block "既定ブランチへの直接の push"
has 'git[^|;&]*[[:space:]]reset[[:space:]]+--hard' && block "git reset --hard"
has 'git[^|;&]*[[:space:]]clean[[:space:]]+-[A-Za-z]*f' && block "git clean -f"
has 'git[^|;&]*[[:space:]]branch[[:space:]]+(-D|--delete[[:space:]]+--force|--force[[:space:]]+--delete)' && block "git branch -D"
has 'git[^|;&]*[[:space:]](checkout|restore)[[:space:]]+(--[[:space:]]+)?\.([[:space:]"]|$)' && block "作業中の変更をまとめて捨てる操作（git checkout . / git restore .）"
has 'gh[[:space:]]+repo[[:space:]]+delete' && block "リポジトリの削除（gh repo delete）"
exit 0
