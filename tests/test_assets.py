"""assets/ のひな形が、秘密情報を Claude に読ませない設定と、SHA で固定したアクションになっていることを確かめる。"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ROOT / "assets" / "claude-settings.json"
WORKFLOWS = sorted((ROOT / "assets" / "workflows").glob("*.yml"))


class ClaudeSettings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(SETTINGS.read_text(encoding="utf-8"))
        cls.permissions = cls.data.get("permissions", {})
        cls.deny = cls.permissions.get("deny", [])

    def test_bypass_mode_is_disabled(self):
        self.assertEqual(self.permissions.get("disableBypassPermissionsMode"), "disable")

    def test_secret_files_are_not_readable(self):
        for name in (".env", ".env.local", ".env.production.local", ".env.production", ".env.development", "release.jks", "upload.keystore"):
            with self.subTest(name=name):
                self.assertTrue(
                    any(rule.startswith("Read(") and self._matches(rule, name) for rule in self.deny),
                    f"{name} を読む操作を止める deny のルールが無い",
                )

    def test_home_credentials_are_not_readable(self):
        for folder in ("~/.ssh", "~/.aws", "~/.gnupg"):
            with self.subTest(folder=folder):
                self.assertIn(f"Read({folder}/**)", self.deny)

    def test_env_examples_stay_readable(self):
        for name in (".env.example", ".env.sample", ".env.template"):
            with self.subTest(name=name):
                self.assertFalse(
                    any(rule.startswith("Read(") and self._matches(rule, name) for rule in self.deny),
                    f"コミットしてよい {name} まで deny に当たる",
                )

    def test_git_hook_is_kept(self):
        commands = [h["command"] for e in self.data["hooks"]["PreToolUse"] for h in e["hooks"]]
        self.assertTrue(any("block-dangerous-git.sh" in c for c in commands))

    @staticmethod
    def _matches(rule, name):
        pattern = rule[len("Read("):-1].removeprefix("**/")
        regex = "^" + re.escape(pattern).replace(r"\*", "[^/]*") + "$"
        return re.match(regex, name) is not None


class PinnedActions(unittest.TestCase):
    def test_actions_are_pinned_to_commit_sha(self):
        self.assertTrue(WORKFLOWS)
        for path in WORKFLOWS:
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                m = re.search(r"\buses:\s*(\S+)(.*)$", line)
                if not m or m.group(1).startswith("./"):
                    continue
                with self.subTest(file=path.name, line=n):
                    self.assertRegex(m.group(1), r"@[0-9a-f]{40}$", "タグではなくコミットの SHA で固定する")
                    self.assertRegex(m.group(2), r"#\s*v\d+\.\d+\.\d+", "固定した版をコメントに書く")


if __name__ == "__main__":
    unittest.main()
