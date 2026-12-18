"""assets/check-leaks.py が拾うべきものを拾い、拾ってはいけないものを拾わないことを確かめる。

例の鍵や個人情報は、このファイルに形のまま書くと、このリポジトリ自身の漏れの検査や
GitHub の秘密の見張りに引っかかる。そのため、どれも実行時に文字をつないで作る。
"""

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_leaks", ROOT / "assets" / "check-leaks.py")
leaks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(leaks)

AWS = "AK" + "IA" + "Q" * 16
GOOGLE = "AI" + "za" + "x" * 35
GITHUB = "gh" + "p_" + "a" * 36
WIN_USER = "C:" + "\\" + "Users" + "\\" + "taro"
MAC_USER = "/" + "Users/" + "taro"
TAILSCALE = "100." + "64.1.26"
LAN = "192." + "168.0.10"
SERIAL = "QV77" + "08RZMZ"
MAIL = "taro" + "@" + "gmail.com"
BEL = chr(7)


def scan(text):
    findings = []
    leaks.scan_line(text, "f:1", [], findings)
    return [(level, name) for level, name, _, _ in findings]


def names(text):
    return {name for _, name in scan(text)}


class Catches(unittest.TestCase):
    def test_keys_fail(self):
        for key in (AWS, GOOGLE, GITHUB):
            with self.subTest(key=key[:4]):
                self.assertIn("FAIL", {level for level, _ in scan(f"key = {key}")})

    def test_user_paths(self):
        for path in (WIN_USER + "\\Desktop", MAC_USER + "/Desktop", '"' + MAC_USER + '/x"', "/" + "home/taro/x",
                     "/c" + MAC_USER + "/proj", "cd /mnt/c" + MAC_USER + "/x"):
            with self.subTest(path=path):
                self.assertIn("ユーザー名を含むパス", names(path))

    def test_private_ips(self):
        self.assertIn("プライベート IP アドレス", names(f"adb connect {TAILSCALE}:5555"))
        self.assertIn("プライベート IP アドレス", names(f"http://{LAN}/"))

    def test_serial_near_context(self):
        self.assertIn("端末のシリアル番号の疑い", names(f"adb -s {SERIAL} install app.apk"))

    def test_email(self):
        self.assertIn("メールアドレス", names(f"連絡先：{MAIL}"))

    def test_control_char(self):
        self.assertIn("制御文字", names("%APPDATA%\\Godot" + BEL + "pp_userdata"))


class DoesNotCatch(unittest.TestCase):
    def test_profile_url_is_not_a_path(self):
        self.assertNotIn("ユーザー名を含むパス", names("https://tone.net/amplitube" + "/users/" + "taro"))
        self.assertNotIn("ユーザー名を含むパス", names("https://example.com" + "/home/" + "taro"))

    def test_emscripten_home(self):
        self.assertNotIn("ユーザー名を含むパス", names('FS.mkdir("/' + 'home/web_user")'))

    def test_git_ssh_remote(self):
        self.assertNotIn("メールアドレス", names("url = git" + "@github.com:owner/repo.git"))

    def test_serial_far_from_context(self):
        line = "usb" + " " * 200 + "AASX" + "02XR " + "GX5P5" + "ZNPYRY"
        self.assertNotIn("端末のシリアル番号の疑い", names(line))

    def test_serial_not_cut_at_window_edge(self):
        line = "adb " + "x" * 50 + " AB12" + "CD34EF56GH78IJ90KLMNOPQRS"
        self.assertNotIn("端末のシリアル番号の疑い", names(line))

    def test_one_key_one_finding(self):
        fails = [n for level, n in scan(f"apiKey: '{GOOGLE}'") if level == "FAIL"]
        self.assertEqual(len(fails), 1)

    def test_tab_and_form_feed(self):
        self.assertNotIn("制御文字", names("a\tb\fc"))


class Repository(unittest.TestCase):
    def run_check(self, files, *args):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            for rel, data in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
            subprocess.run(["git", "-c", "core.autocrlf=false", "add", "-A"], cwd=root, check=True)
            r = subprocess.run(
                [sys.executable, str(ROOT / "assets" / "check-leaks.py"), str(root), *args],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
            )
            return r.returncode, r.stdout

    def test_checker_does_not_flag_itself(self):
        code, out = self.run_check({
            "scripts/check-leaks.py": (ROOT / "assets" / "check-leaks.py").read_text(encoding="utf-8"),
            ".leaks-allow": "ShareServerAddressTest\\.kt\n",
        })
        self.assertEqual(code, 0, out)
        self.assertIn("FAIL 0 / WARN 0", out)

    def test_debug_keystore_is_warn(self):
        code, out = self.run_check({"android/debug.keystore": b"\xfe\xed\xfe\xed"})
        self.assertEqual(code, 0, out)
        self.assertIn("Android のデバッグ用の鍵", out)

    def test_release_keystore_fails(self):
        code, out = self.run_check({"android/release.keystore": b"\xfe\xed\xfe\xed"})
        self.assertEqual(code, 1, out)

    def test_env_file_fails(self):
        code, out = self.run_check({".env": "X=1\n"})
        self.assertEqual(code, 1, out)


if __name__ == "__main__":
    unittest.main()
