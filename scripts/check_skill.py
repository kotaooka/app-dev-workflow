import json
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
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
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


def reference_links():
    """Paths that the reference files point to must exist."""
    missing = []
    for ref in sorted((ROOT / "references").glob("*.md")) + sorted((ROOT / "m365" / "references").glob("*.md")):
        text = ref.read_text(encoding="utf-8")
        for path in set(re.findall(r"`((?:references|assets)/[^`\s*]+)`", text)):
            name = path.split("/", 1)[1]
            here = ROOT / path
            beside = ref.parent / name if path.startswith("references/") else None
            if not here.exists() and not (beside and beside.exists()):
                missing.append(f"{ref.relative_to(ROOT).as_posix()} -> {path}")
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    for ref in sorted((ROOT / "references").glob("*.md")):
        for section in set(re.findall(r"SKILL\.md の「([^」]+)」", ref.read_text(encoding="utf-8"))):
            if section not in skill:
                missing.append(f"{ref.name} -> SKILL.md の「{section}」")
    if missing:
        fail(f"reference files point to missing paths: {missing}")


def profile_not_tracked():
    tracked = subprocess.run(
        ["git", "ls-files", "profile.md"], cwd=ROOT, capture_output=True, text=True, check=False
    ).stdout.strip()
    if tracked:
        fail("profile.md is committed; it holds personal settings and must stay untracked")


M365_ALLOWED = {".json", ".xml", ".yaml", ".yml", ".ini", ".config", ".utf8", ".docx", ".doc", ".docm", ".pdf", ".ppt", ".pptx", ".ppsm", ".xlsx", ".xls", ".xlsm", ".csv", ".tsv", ".txt", ".rtf", ".md", ".html", ".htm", ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".log", ".py", ".js", ".mjs", ".cjs", ".ts", ".mts", ".sh", ".bash"}


def check_m365(version):
    path = ROOT / "m365" / "SKILL.md"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        fail("m365/SKILL.md must be UTF-8 without BOM")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        fail("m365/SKILL.md has no frontmatter")
    data = yaml.safe_load(match.group(1))
    name = str(data.get("name") or "")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
        fail(f"m365 name is invalid: {name!r}")
    desc = str(data.get("description") or "")
    if not desc or len(desc) > 1024:
        fail(f"m365 description length {len(desc)} (1-1024)")
    body = text[match.end():]
    if len(body) >= 20000:
        fail(f"m365 SKILL.md body is {len(body)} characters (must be under 20000)")
    m = re.search(r"版：(\d+\.\d+\.\d+)", body)
    if not m or m.group(1) != version:
        fail(f"m365 version {m.group(1) if m else None} does not match {version}")
    shared = {"spec", "design", "plan", "testing", "debug", "web"}
    for ref in set(re.findall(r"`references/([a-z0-9\-]+)\.md`", body)):
        if ref not in shared and not (ROOT / "m365" / "references" / f"{ref}.md").exists():
            fail(f"m365 references/{ref}.md is missing")
    import tempfile
    sys.path.insert(0, str(ROOT / "scripts"))
    from m365_refs import transform
    tmp = Path(tempfile.mkdtemp())
    errors = transform(ROOT, tmp)
    if errors:
        fail("M365 references: " + "; ".join(errors))
    for ref in sorted(shared):
        shared_text = (tmp / f"{ref}.md").read_text(encoding="utf-8")
        for section in set(re.findall(r"SKILL\.md の「([^」]+)」", shared_text)):
            if section not in body:
                fail(f"references/{ref}.md (M365) points to SKILL.md の「{section}」, which m365/SKILL.md does not have")
        for linked in set(re.findall(r"`references/([a-z0-9\-]+)\.md`", shared_text)):
            bundled = linked in shared or (ROOT / "m365" / "references" / f"{linked}.md").exists()
            if not bundled and f"{linked}.md" not in body:
                fail(f"references/{ref}.md links {linked}.md, which is not in the M365 package; list it in m365/SKILL.md")
        bundled_scripts = {"check-web.mjs"}
        skill_scripts = {p.name for p in (ROOT / "assets").rglob("*") if p.suffix in (".py", ".mjs", ".ps1", ".cmd", ".sh", ".bat")}
        for script in skill_scripts:
            if script in shared_text and script not in bundled_scripts and script not in body:
                fail(f"references/{ref}.md mentions {script}, which is not in the M365 package; say what to do instead in m365/SKILL.md")
    print(f"OK: {name} {version} (body {len(body)} characters)")


def check_m365_package(path):
    import zipfile
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
    if "SKILL.md" not in names:
        fail("SKILL.md must be at the root of the M365 package")
    for n in names:
        ext = Path(n).suffix.lower()
        if ext not in M365_ALLOWED:
            fail(f"file type not supported by Copilot Chat skills: {n}")
        if n.count("/") > 2:
            fail(f"directory too deep for Copilot skills: {n}")
        if Path(n).name in ("profile.md", "profile.example.md"):
            fail(f"personal settings must not be in the M365 package: {n}")
    sys.path.insert(0, str(ROOT / "scripts"))
    from m365_refs import forbidden_hits
    with zipfile.ZipFile(path) as z:
        for n in names:
            if n.startswith(("references/", "scripts/")):
                for hit in forbidden_hits(n, z.read(n).decode("utf-8")):
                    fail(f"GitHub/Google Fonts wording left in the M365 package: {hit}")
    print(f"OK: M365 package {len(names)} files")


def check_plugin(name, version):
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    if plugin.get("name") != name:
        fail(f"plugin.json name {plugin.get('name')} does not match {name}")
    if plugin.get("version") != version:
        fail(f"plugin.json version {plugin.get('version')} does not match {version}")
    if [p.get("name") for p in market.get("plugins", [])] != [name]:
        fail("marketplace.json must list exactly the app-dev-workflow plugin")


def main():
    data, text = frontmatter()
    if len(sys.argv) > 1 and sys.argv[1] == "--print-version":
        print(data["metadata"]["version"])
        return
    if len(sys.argv) > 2 and sys.argv[1] == "--m365-package":
        check_m365_package(sys.argv[2])
        return
    referenced_files(text)
    reference_links()
    profile_not_tracked()
    check_m365(str(data["metadata"]["version"]))
    check_plugin(data["name"], str(data["metadata"]["version"]))
    tag = sys.argv[1] if len(sys.argv) > 1 else ""
    version = str(data["metadata"]["version"])
    if tag and tag != f"v{version}":
        fail(f"tag {tag} does not match metadata.version {version}")
    print(f"OK: {data['name']} {version}")


if __name__ == "__main__":
    main()
