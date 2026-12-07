#!/usr/bin/env python3
"""AI Setup Community: opt-in, project-scoped AI agent setup."""
from __future__ import annotations

import argparse
import ast
import json
import os
from pathlib import Path
import shlex
import shutil
import sys

ROOT = Path(__file__).resolve().parent
VERSION = "0.1.0"
MAX_RULE_BYTES = 10_000
POINTER = """# AI Setup Community

Follow the existing project instructions and the user's request. For this project,
read `.agents/ai-setup/WORKFLOW.md`, `BRIEF.md` and `ACCEPTANCE.md` in that
directory. Activate only skills relevant to the current task. Do not install
software, send data externally, or deploy without appropriate authorization.
"""
def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def catalog() -> dict:
    return json.loads(read("catalog.json"))


def bundle_names(names: list[str]) -> list[str]:
    bundles = catalog()["bundles"]
    result = []
    for name in names:
        if name not in bundles:
            raise ValueError(f"Unknown bundle: {name}. Choose from {', '.join(bundles)}")
        for skill in bundles[name]:
            if skill not in result:
                result.append(skill)
    return result


def skill_files(names: list[str]) -> dict[str, str]:
    result = {}
    for skill in bundle_names(names):
        src = ROOT / "skills" / skill
        if not (src / "SKILL.md").is_file():
            raise ValueError(f"Missing skill: {skill}")
        for f in sorted(src.rglob("*")):
            if f.is_symlink():
                raise ValueError(f"Unexpected symlink in skill: {skill}")
            if f.is_file():
                result[f".agents/skills/{skill}/{f.relative_to(src).as_posix()}"] = f.read_text(encoding="utf-8")
    return result


def destination(base: Path, rel: str) -> Path:
    parts = Path(rel).parts
    if not parts or Path(rel).is_absolute() or ".." in parts:
        raise ValueError(f"Invalid relative path: {rel}")
    path = base
    for part in parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Refusing symlink: {path}")
        if path.exists() and path != base / rel and not path.is_dir():
            raise ValueError(f"Parent is not a directory: {path}")
    return path


def write_new(base: Path, files: dict[str, str], dry_run: bool) -> tuple[int, int]:
    """Preflight paths; create only missing files. Never overwrite existing files."""
    if not base.is_dir() or base.is_symlink():
        raise ValueError(f"Choose an existing directory: {base}")
    plan = []
    conflicts = 0
    for rel, content in files.items():
        p = destination(base, rel)
        if p.exists():
            if not p.is_file():
                raise ValueError(f"Destination is not a regular file: {p}")
            same = p.read_text(encoding="utf-8", errors="replace") == content
            print(f"{'unchanged' if same else 'preserved'} {rel}")
            conflicts += not same
        else:
            plan.append((rel, content))
    for rel, content in plan:
        print(f"{'would create' if dry_run else 'create'} {rel}")
        if dry_run:
            continue
        path = destination(base, rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path = destination(base, rel)
        with path.open("x", encoding="utf-8", newline="\n") as f:
            f.write(content)
    return len(plan), conflicts


def project_files(profile: str, extra: list[str]) -> dict[str, str]:
    cfg = catalog()["profiles"][profile]
    bundles = list(dict.fromkeys(cfg["bundles"] + extra))
    base = f"workflows/{profile}"
    files = {
        "AGENTS.md": POINTER,
        ".agents/rules/ai-setup-community.md": "---\ntrigger: always_on\n---\n\n" + POINTER,
        ".agents/ai-setup/AGENTS-snippet.md": POINTER,
        ".agents/ai-setup/WORKFLOW.md": read(base + "/WORKFLOW.md"),
        ".agents/ai-setup/BRIEF.md": read(base + "/BRIEF.md"),
        ".agents/ai-setup/ACCEPTANCE.md": read(base + "/ACCEPTANCE.md"),
        ".agents/ai-setup/PROJECT.json": json.dumps(
            {"schema": 1, "profile": profile, "bundles": bundles,
             "skills": bundle_names(bundles)}, indent=2) + "\n",
    }
    files.update(skill_files(bundles))
    return files


def rules_files(agent: str) -> dict[str, str]:
    common = read("rules/common.md")
    files = {}
    if agent in ("codex", "all"):
        files[".codex/AGENTS.md"] = common + "\n" + read("rules/codex.md")
    if agent in ("antigravity", "all"):
        compiled = common + "\n" + read("rules/antigravity.md")
        files[".gemini/config/rules/ai-setup-community.md"] = compiled
    if any(len(text.encode("utf-8")) > MAX_RULE_BYTES for text in files.values()):
        raise ValueError("Compiled rules exceed context budget")
    return files


def hook_files(home: Path) -> dict[str, str]:
    if os.name == "nt":
        raise ValueError("Native hook installation is experimental on macOS/Linux only")
    prefix = ".local/share/ai-setup-community/hooks"
    files = {f"{prefix}/{name}": read(f"hooks/{name}") for name in
             ("pre_tool_guard.py", "stop_syntax_gate.py")}
    config = json.loads(read("hooks/hooks.json"))
    for spec in config.values():
        for event in ("PreToolUse", "Stop"):
            for group in spec.get(event, []):
                for hook in group["hooks"]:
                    hook["command"] = shlex.join([sys.executable, str(home / prefix / hook.pop("script"))])
    files[".gemini/config/hooks.json"] = json.dumps(config, indent=2) + "\n"
    return files


def check_source() -> None:
    c = catalog()
    for bundle in c["bundles"]:
        skill_files([bundle])
    for profile in c["profiles"]:
        project_files(profile, [])
    rules_files("all")
    for path in ROOT.glob("hooks/*.py"):
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    json.loads(read("hooks/hooks.json"))


def doctor(project: Path | None, home: Path) -> int:
    check_source()
    print(f"AI Setup Community {VERSION}: source catalog, rule budget and hook syntax OK")
    for program in ("git", "python3", "node", "npm"):
        print(f"{program}: {'available' if shutil.which(program) else 'not found (optional for setup)'}")
    for rel in (".codex/AGENTS.md", ".gemini/config/rules/ai-setup-community.md", ".gemini/config/hooks.json"):
        p = destination(home, rel)
        print(f"global {rel}: {'present' if p.is_file() else 'not installed (optional)'}")
    if project:
        manifest = destination(project, ".agents/ai-setup/PROJECT.json")
        if not manifest.is_file():
            print("Project is not initialized."); return 1
        config = json.loads(manifest.read_text(encoding="utf-8"))
        expected = bundle_names(config["bundles"])
        if config["skills"] != expected or config["profile"] not in catalog()["profiles"]:
            raise ValueError("Unexpected project manifest; review before continuing")
        missing = [s for s in expected if not destination(project, f".agents/skills/{s}/SKILL.md").is_file()]
        for name in ("WORKFLOW.md", "BRIEF.md", "ACCEPTANCE.md"):
            if not destination(project, f".agents/ai-setup/{name}").is_file():
                missing.append(name)
        print(f"Project profile: {config['profile']}; planned skills: {len(expected)}")
        if missing:
            print("Missing: " + ", ".join(missing)); return 1
        print("Project files present. Actual agent discovery must be checked in the agent UI.")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    subs = p.add_subparsers(dest="cmd", required=True)
    project = subs.add_parser("project")
    ps = project.add_subparsers(dest="action", required=True)
    ps.add_parser("list")
    init = ps.add_parser("init")
    init.add_argument("profile", choices=list(catalog()["profiles"]))
    init.add_argument("--project", type=Path, default=Path.cwd())
    init.add_argument("--bundle", action="append", default=[], help="Optional extra bundle; repeatable")
    init.add_argument("--dry-run", action="store_true")
    skills = subs.add_parser("skills")
    ss = skills.add_subparsers(dest="action", required=True)
    ss.add_parser("list")
    si = ss.add_parser("install")
    si.add_argument("--bundle", action="append", required=True)
    si.add_argument("--project", type=Path, default=Path.cwd())
    si.add_argument("--dry-run", action="store_true")
    rules = subs.add_parser("rules")
    rs = rules.add_subparsers(dest="action", required=True)
    rs.add_parser("check")
    sync = rs.add_parser("sync")
    sync.add_argument("--agent", choices=["codex", "antigravity", "all"], default="all")
    sync.add_argument("--home", type=Path, default=Path.home())
    sync.add_argument("--dry-run", action="store_true")
    hooks = subs.add_parser("hooks")
    hs = hooks.add_subparsers(dest="action", required=True)
    hi = hs.add_parser("install")
    hi.add_argument("--home", type=Path, default=Path.home())
    hi.add_argument("--dry-run", action="store_true")
    d = subs.add_parser("doctor")
    d.add_argument("--project", type=Path)
    d.add_argument("--home", type=Path, default=Path.home())
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.cmd == "project":
            if args.action == "list":
                for key, data in catalog()["profiles"].items():
                    print(f"{key:20s} {data['description']} ({', '.join(data['bundles'])})")
                return 0
            files = project_files(args.profile, args.bundle)
            _, conflicts = write_new(args.project.absolute(), files, args.dry_run)
            print("Review .agents/ai-setup/BRIEF.md and ACCEPTANCE.md before starting.")
            if conflicts:
                print("Existing files were preserved. Review AGENTS-snippet.md and reconcile differences manually.")
            return 0
        if args.cmd == "skills":
            if args.action == "list":
                for name, entries in catalog()["bundles"].items():
                    print(f"{name}: {', '.join(entries)}")
                return 0
            _, conflicts = write_new(args.project.absolute(), skill_files(args.bundle), args.dry_run)
            return 1 if conflicts else 0
        if args.cmd == "rules":
            if args.action == "check":
                for path, content in rules_files("all").items():
                    print(f"{path}: {len(content.encode('utf-8'))}/{MAX_RULE_BYTES} bytes")
                return 0
            _, conflicts = write_new(args.home.absolute(), rules_files(args.agent), args.dry_run)
            if conflicts:
                print("Existing rules preserved. Merge reviewed rules manually.")
            return 1 if conflicts else 0
        if args.cmd == "hooks":
            home = args.home.absolute()
            files = hook_files(home)
            cfg = destination(home, ".gemini/config/hooks.json")
            if cfg.exists() and cfg.read_text(encoding="utf-8") != files[".gemini/config/hooks.json"]:
                print("Existing hooks configuration preserved. Review and merge manually; no writes made.")
                return 1
            # A preexisting modified hook script must not be activated by a new configuration.
            for rel, content in files.items():
                target = destination(home, rel)
                if target.exists() and target.read_text(encoding="utf-8") != content:
                    raise ValueError(f"Existing modified hook preserved: {rel}")
            _, conflicts = write_new(home, files, args.dry_run)
            print("Hooks are experimental; validate actual client behavior. They are not a security sandbox.")
            return 1 if conflicts else 0
        if args.cmd == "doctor":
            return doctor(args.project.absolute() if args.project else None, args.home.absolute())
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
