"""assets/block-dangerous-git.sh が、取り消せない git の操作を止め、ふつうの操作を通すことを確かめる。"""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "assets" / "block-dangerous-git.sh"
SH = shutil.which("sh") or shutil.which("bash")


@unittest.skipUnless(SH, "sh が無い")
class Hook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.main = root / "main"
        cls.feature = root / "feature"
        for path, branch in ((cls.main, "main"), (cls.feature, "feature")):
            path.mkdir()
            subprocess.run(["git", "init", "-q", "-b", branch], cwd=path, check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_hook(self, command, cwd):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}, ensure_ascii=False)
        r = subprocess.run([SH, str(HOOK)], input=payload.encode("utf-8"), cwd=cwd, capture_output=True, check=False)
        return r.returncode

    def assertBlocked(self, command, cwd=None):
        self.assertEqual(self.run_hook(command, cwd or self.feature), 2, command)

    def assertAllowed(self, command, cwd=None):
        self.assertEqual(self.run_hook(command, cwd or self.feature), 0, command)

    def test_blocks(self):
        for command in (
            "git push --force",
            "git push -f origin feature",
            "git -c core.x=1 push --force-with-lease",
            "git push origin +feature",
            "git push origin HEAD:main",
            "git reset --hard HEAD~1",
            "git clean -fd",
            "git checkout -- .",
            "git restore .",
            "git stash clear",
            "git switch -f main",
            "git switch --force main",
            "git switch --discard-changes main",
            "gh repo delete owner/repo --yes",
            "cd sub && git reset --hard",
            "git commit -m x; git push --force",
        ):
            with self.subTest(command=command):
                self.assertBlocked(command)

    def test_push_from_main(self):
        self.assertBlocked("git push", self.main)
        self.assertBlocked("git push origin HEAD", self.main)
        self.assertBlocked("git push --follow-tags", self.main)

    def test_allows(self):
        for command in (
            "git push -u origin feature",
            "git push origin v1.2.0",
            "git checkout -b feature2",
            "git switch main",
            "git switch -c feature3",
            "git restore --staged .",
            "git clean -n",
            "git stash pop",
            "git status",
            'echo "a; git push --force"',
        ):
            with self.subTest(command=command):
                self.assertAllowed(command)

    def test_tags_from_main(self):
        self.assertAllowed("git push --tags", self.main)
        self.assertAllowed("git push origin --tags", self.main)

    def test_heredoc_body_is_not_a_command(self):
        self.assertAllowed("git commit -F - <<'EOF'\ngit reset --hard は使わない\ngit push --force もしない\nEOF")
        self.assertAllowed('git commit -F - <<"EOF"\ngit clean -fd\nEOF')
        self.assertAllowed("cat > notes.md <<EOF\ngit checkout -- .\nEOF")

    def test_command_after_heredoc_is_checked(self):
        self.assertBlocked("git commit -F - <<'EOF'\nmessage\nEOF\ngit push --force")

    def test_multiline_body_is_not_a_command(self):
        self.assertAllowed('gh pr create --title x --body "## 手順\ngit push --force はしない\ngit reset --hard も"')
        self.assertAllowed("gh pr create --title x --body \"$(cat <<'EOF'\n## 手順\ngit push --force はしない\nEOF\n)\"")

    def test_here_string_is_not_a_heredoc(self):
        self.assertBlocked("cat <<< hello\ngit reset --hard")

    def test_lookalikes_do_not_hide_commands(self):
        for command in (
            'echo "a <<B"\ngit push --force',
            "# note <<EOF\ngit reset --hard",
            "echo $((x<<y))\ngit reset --hard",
            "cat <<END-X\nbody\nEND-X\ngit push --force",
            "echo '\"'\ngit push --force\necho '\"'",
            'echo \\"\ngit push --force\necho "x"',
            "sed 's/\"//g' f\ngit push --force\necho \"x\"",
            "# don't do this\ngit reset --hard",
            "cat <<EOF\nbody\nEOF\ngit push --force",
        ):
            with self.subTest(command=command):
                self.assertBlocked(command)

    def test_quotes_and_comments_are_not_commands(self):
        self.assertAllowed("echo 'git reset --hard'")
        self.assertAllowed("ls # git push --force")
        self.assertAllowed("gh pr create --body \"it's done\ngit push --force はしない\"")


if __name__ == "__main__":
    unittest.main()
