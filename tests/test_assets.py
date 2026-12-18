"""assets/ のひな形が、秘密情報を Claude に読ませない設定と、SHA で固定したアクションになっていること、M365 版の PowerShell のひな形が利用者のファイルを守ることを確かめる。"""

import importlib.util
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ROOT / "assets" / "claude-settings.json"
RELEASE = ROOT / "references" / "release.md"
SIGNING_WIZARD = ROOT / "assets" / "wizard" / "android-signing.ps1"
WORKFLOWS = sorted((ROOT / "assets" / "workflows").glob("*.yml")) + sorted((ROOT / ".github" / "workflows").glob("*.yml"))


def load_check_leaks():
    spec = importlib.util.spec_from_file_location("check_leaks", ROOT / "assets" / "check-leaks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def glob_regex(pattern):
    out = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return "".join(out)


def rule_matches(pattern, target):
    if pattern.startswith("//"):
        return target.startswith("/") and re.fullmatch(glob_regex(pattern[2:]), target[1:]) is not None
    if pattern.startswith("~/"):
        return target.startswith("~/") and re.fullmatch(glob_regex(pattern[2:]), target[2:]) is not None
    if pattern.startswith("/") or target.startswith(("~/", "/")):
        return False
    pattern = pattern.removeprefix("./")
    if "/" in pattern:
        return re.fullmatch(glob_regex(pattern), target) is not None
    return re.fullmatch("(?:.*/)?" + glob_regex(pattern), target) is not None


def read_patterns(rules):
    return [r[len("Read("):-1] for r in rules if r.startswith("Read(") and r.endswith(")")]


def denied(rules, target):
    by_relative = False
    by_home = False
    for pattern in read_patterns(rules):
        if pattern.startswith("!"):
            if rule_matches(pattern[1:], target):
                by_relative = False
        elif rule_matches(pattern, target):
            if pattern.startswith(("~/", "//")):
                by_home = True
            else:
                by_relative = True
    return by_relative or by_home


class Matcher(unittest.TestCase):
    def test_bare_name_matches_at_any_depth_inside_the_project_only(self):
        self.assertTrue(denied(["Read(*.jks)"], "release.jks"))
        self.assertTrue(denied(["Read(*.jks)"], "app/keys/release.jks"))
        self.assertFalse(denied(["Read(*.jks)"], "~/keys/release.jks"))
        self.assertFalse(denied(["Read(*.jks)"], "/c/Users/<name>/keys/release.jks"))

    def test_home_rule_matches_only_under_home(self):
        self.assertTrue(denied(["Read(~/keys/**)"], "~/keys/app-release.jks"))
        self.assertFalse(denied(["Read(~/keys/**)"], "keys/app-release.jks"))
        self.assertFalse(denied(["Read(~/.gradle/gradle.properties)"], "gradle.properties"))

    def test_absolute_rule_matches_normalized_windows_paths(self):
        self.assertTrue(denied(["Read(//*/Users/*/keys/**)"], "/c/Users/<name>/keys/app-release.jks"))
        self.assertFalse(denied(["Read(//*/Users/*/keys/**)"], "keys/app-release.jks"))
        self.assertFalse(denied(["Read(//*/Users/*/keys/**)"], "/home/user/keys/app-release.jks"))

    def test_negation_carves_out_only_after_the_rule(self):
        self.assertFalse(denied(["Read(.env.*)", "Read(!.env.example)"], ".env.example"))
        self.assertTrue(denied(["Read(!.env.example)", "Read(.env.*)"], ".env.example"))
        self.assertTrue(denied(["Read(.env.*)", "Read(!.env.example)"], ".env.staging"))


class ClaudeSettings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(SETTINGS.read_text(encoding="utf-8"))
        cls.permissions = cls.data.get("permissions", {})
        cls.deny = cls.permissions.get("deny", [])

    def assertDenied(self, target):
        self.assertTrue(denied(self.deny, target), f"{target} を読む操作を止める deny のルールが無い")

    def assertReadable(self, target):
        self.assertFalse(denied(self.deny, target), f"{target} まで deny に当たる")

    def test_bypass_mode_is_disabled(self):
        self.assertEqual(self.permissions.get("disableBypassPermissionsMode"), "disable")

    def test_files_check_leaks_treats_as_secret_are_denied(self):
        for label, patterns, allowed in load_check_leaks().SENSITIVE_FILES:
            if label.startswith("ローカル設定"):
                continue
            for pattern in patterns:
                name = pattern.replace("*", "prod")
                for target in (name, f"app/{name}"):
                    with self.subTest(target=target):
                        self.assertDenied(target)
            for name in allowed:
                if name == "debug.keystore":
                    continue
                for target in (name, f"app/{name}"):
                    with self.subTest(target=target):
                        self.assertReadable(target)

    def test_common_env_names_are_denied(self):
        for name in (".env", ".env.local", ".env.production.local", ".env.production", ".env.development", ".env.staging", ".env.test", "prod.env"):
            with self.subTest(name=name):
                self.assertDenied(name)

    def test_release_keystore_location_from_release_md_is_denied(self):
        paths = re.findall(r'"\$HOME\\([^"]+\.jks)"', RELEASE.read_text(encoding="utf-8"))
        self.assertTrue(paths, "release.md に keystore の置き場所が見つからない")
        for path in paths:
            target = "~/" + path.replace("\\", "/").replace("<app>", "app")
            with self.subTest(target=target):
                self.assertDenied(target)

    def test_release_keystore_location_from_wizard_is_denied(self):
        m = re.search(r'Join-Path \(Join-Path \$HOME "([^"]+)"\) "\$name-release\.jks"', SIGNING_WIZARD.read_text(encoding="utf-8"))
        self.assertIsNotNone(m, "案内スクリプトに keystore の既定の置き場所が見つからない")
        self.assertDenied(f"~/{m.group(1)}/app-release.jks")

    def test_home_credentials_are_denied_on_each_os(self):
        for target in (
            "~/.ssh/id_ed25519",
            "~/.aws/credentials",
            "~/.azure/msal_token_cache.json",
            "~/.kube/config",
            "~/.docker/config.json",
            "~/.config/gcloud/application_default_credentials.json",
            "~/AppData/Roaming/gcloud/application_default_credentials.json",
            "~/.gnupg/private-keys-v1.d/key.key",
            "~/AppData/Roaming/gnupg/private-keys-v1.d/key.key",
            "~/.config/gh/hosts.yml",
            "~/AppData/Roaming/GitHub CLI/hosts.yml",
            "~/.git-credentials",
            "~/.netrc",
            "~/.npmrc",
            "~/.pypirc",
            "~/.gradle/gradle.properties",
        ):
            with self.subTest(target=target):
                self.assertDenied(target)

    def test_windows_home_credentials_are_denied_without_relying_on_tilde(self):
        for target in (
            "/c/Users/<name>/keys/app-release.jks",
            "/c/Users/<name>/.ssh/id_ed25519",
            "/c/Users/<name>/.aws/credentials",
            "/c/Users/<name>/.azure/msal_token_cache.json",
            "/c/Users/<name>/.kube/config",
            "/c/Users/<name>/.docker/config.json",
            "/c/Users/<name>/AppData/Roaming/gcloud/application_default_credentials.json",
            "/c/Users/<name>/AppData/Roaming/gnupg/private-keys-v1.d/key.key",
            "/c/Users/<name>/AppData/Roaming/GitHub CLI/hosts.yml",
            "/c/Users/<name>/.git-credentials",
            "/c/Users/<name>/.netrc",
            "/c/Users/<name>/.npmrc",
            "/c/Users/<name>/.pypirc",
            "/c/Users/<name>/.gradle/gradle.properties",
            "/d/Users/<other>/keys/app-release.jks",
        ):
            with self.subTest(target=target):
                self.assertDenied(target)

    def test_project_files_stay_readable(self):
        for target in (".env.example", "app/.env.sample", ".env.template", "README.md", "gradle.properties", "local.properties", "app/build.gradle.kts", "package.json", ".npmrc"):
            with self.subTest(target=target):
                self.assertReadable(target)

    def test_every_negation_follows_a_rule_it_carves(self):
        patterns = read_patterns(self.deny)
        for i, pattern in enumerate(patterns):
            if not pattern.startswith("!"):
                continue
            with self.subTest(pattern=pattern):
                earlier = [p for p in patterns[:i] if not p.startswith(("!", "~/", "//"))]
                self.assertTrue(any(rule_matches(p, pattern[1:]) for p in earlier), "! の行は、それが外すルールより後に置く")

    def test_git_hook_is_kept(self):
        commands = [h["command"] for e in self.data["hooks"]["PreToolUse"] for h in e["hooks"]]
        self.assertTrue(any("block-dangerous-git.sh" in c for c in commands))


class PinnedActions(unittest.TestCase):
    def test_actions_are_pinned_to_commit_sha(self):
        self.assertTrue(WORKFLOWS)
        for path in WORKFLOWS:
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                m = re.search(r"\buses:\s*(\S+)(.*)$", line)
                if not m or m.group(1).startswith("./"):
                    continue
                with self.subTest(file=str(path.relative_to(ROOT)), line=n):
                    self.assertRegex(m.group(1), r"@[0-9a-f]{40}$", "タグではなくコミットの SHA で固定する")
                    self.assertRegex(m.group(2), r"#\s*v\d+\.\d+\.\d+", "固定した版をコメントに書く")


BRIDGE = ROOT / "m365" / "references" / "powershell-bridge.md"
WRITE_OPS = ("Copy-Item", "Set-Content", "WriteAllText", ".Save(", ".SaveAs(")


def bridge_blocks(text=None):
    return re.findall(r"```powershell\n(.*?)```", BRIDGE.read_text(encoding="utf-8") if text is None else text, re.DOTALL)


def constrained_write_block():
    text = BRIDGE.read_text(encoding="utf-8").split("## 制約付き言語モードのとき", 1)[1]
    return next(b for b in bridge_blocks(text) if "Set-Content" in b)


def run_pwsh(script, cwd, constrained=False):
    pwsh = shutil.which("pwsh")
    prefix = "[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)\n"
    prefix += "$ExecutionContext.SessionState.LanguageMode = 'ConstrainedLanguage'\n" if constrained else ""
    with tempfile.TemporaryDirectory() as scripts:
        path = Path(scripts) / "run.ps1"
        path.write_text(prefix + script, encoding="utf-8")
        result = subprocess.run([pwsh, "-NoProfile", "-File", str(path)], check=False, cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return result.stdout + result.stderr


class M365Bridge(unittest.TestCase):
    def test_every_block_that_writes_stops_on_error_first(self):
        for block in bridge_blocks():
            positions = [block.find(op) for op in WRITE_OPS if op in block]
            if not positions:
                continue
            with self.subTest(block=block.splitlines()[0]):
                stop = block.find("$ErrorActionPreference = 'Stop'")
                self.assertNotEqual(stop, -1, "書き換えるコードはエラーで止める")
                self.assertLess(stop, min(positions), "書き換える前にエラーで止める設定にする")

    def test_workbooks_are_opened_with_macros_and_events_disabled(self):
        blocks = [b for b in bridge_blocks() if "Workbooks.Open" in b]
        self.assertTrue(blocks)
        for block in blocks:
            opened = block.find("Workbooks.Open")
            self.assertLess(block.find("$excel.AutomationSecurity = 3"), opened)
            self.assertNotEqual(block.find("$excel.AutomationSecurity = 3"), -1)
            self.assertNotEqual(block.find("$excel.EnableEvents = $false"), -1)
            self.assertLess(block.find("$excel.EnableEvents = $false"), opened)

    @unittest.skipUnless(shutil.which("pwsh"), "pwsh が無い")
    def test_constrained_write_leaves_the_file_when_the_backup_fails(self):
        block = constrained_write_block()
        name = "a" * 236 + ".py"
        script = block.replace("'main.py'", f"'{name}'").replace("（ここに新しい中身）", "new")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / name
            target.write_text("original\n", encoding="utf-8")
            out = run_pwsh(script, tmp, constrained=True)
            self.assertEqual(target.read_text(encoding="utf-8"), "original\n", out)
            self.assertIn("エラー", out)
            self.assertNotIn("書き換えました", out)

    @unittest.skipUnless(shutil.which("pwsh"), "pwsh が無い")
    def test_constrained_write_replaces_the_file_and_keeps_a_backup(self):
        block = constrained_write_block()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "main.py").write_text("original\n", encoding="utf-8")
            out = run_pwsh(block.replace("（ここに新しい中身）", "new"), tmp, constrained=True)
            self.assertIn("書き換えました", out)
            self.assertEqual((Path(tmp) / "main.py").read_text(encoding="utf-8-sig").strip(), "new")
            backups = list(Path(tmp).glob("main.py.bak-*"))
            self.assertEqual(len(backups), 1, out)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), "original\n")

    @unittest.skipUnless(shutil.which("pwsh"), "pwsh が無い")
    def test_folder_listing_skips_virtual_environments_and_caps_the_output(self):
        block = next(b for b in bridge_blocks() if "$MaxFiles" in b)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in ("main.py", "src/core.py", "venvdocs/readme.md", "venv/Lib/site.py", "node_modules/x/index.js", "src/__pycache__/core.pyc"):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text("x", encoding="utf-8")
            for constrained in (False, True):
                with self.subTest(constrained=constrained):
                    out = run_pwsh(block, tmp, constrained=constrained)
                    for shown in ("main.py", "core.py", "venvdocs"):
                        self.assertIn(shown, out)
                    for hidden in ("site.py", "index.js", "core.pyc"):
                        self.assertNotIn(hidden, out)
            for i in range(305):
                (root / "many" / f"f{i}.txt").parent.mkdir(exist_ok=True)
                (root / "many" / f"f{i}.txt").write_text("x", encoding="utf-8")
            out = run_pwsh(block, tmp)
            self.assertIn("ほかに 8 個", out)


if __name__ == "__main__":
    unittest.main()
