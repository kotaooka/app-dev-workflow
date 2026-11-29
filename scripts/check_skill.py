import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}


def fail(message):
    print(f"NG: {message}")
    sys.exit(1)


def frontmatter():
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        fail("SKILL.md has no frontmatter")
    data = yaml.safe_load(match.group(1))
    extra = set(data) - ALLOWED
    if extra:
        fail(f"unexpected frontmatter keys: {sorted(extra)}")
    for key in ("name", "description"):
        if not data.get(key):
            fail(f"frontmatter '{key}' is empty")
    if len(data["description"]) > 1024:
        fail(f"description is {len(data['description'])} characters (max 1024)")
    version = (data.get("metadata") or {}).get("version")
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(version or "")):
        fail("metadata.version must look like 1.2.3")
    return data, text


def referenced_files(text):
    missing = []
    for path in sorted(set(re.findall(r"`((?:references|assets)/[^`\s]+)`", text))):
        if not (ROOT / path).exists():
            missing.append(path)
    if missing:
        fail(f"referenced files are missing: {missing}")


def profile_not_tracked():
    tracked = subprocess.run(
        ["git", "ls-files", "profile.md"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    if tracked:
        fail("profile.md is committed; it holds personal settings and must stay untracked")


def main():
    data, text = frontmatter()
    if len(sys.argv) > 1 and sys.argv[1] == "--print-version":
        print(data["metadata"]["version"])
        return
    referenced_files(text)
    profile_not_tracked()
    tag = sys.argv[1] if len(sys.argv) > 1 else ""
    version = str(data["metadata"]["version"])
    if tag and tag != f"v{version}":
        fail(f"tag {tag} does not match metadata.version {version}")
    print(f"OK: {data['name']} {version}")


if __name__ == "__main__":
    main()
