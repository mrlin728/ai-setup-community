#!/usr/bin/env python3
"""AI Setup Community: opt-in, project-scoped AI agent setup."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

import sync_core as sync

ROOT = Path(__file__).resolve().parent
VERSION = "0.1.0"
MAX_RULE_BYTES = 10_000
POINTER = """# AI Setup Community

Follow the existing project instructions and the user's request. For this project,
read `.agents/ai-setup/WORKFLOW.md`, `BRIEF.md` and `ACCEPTANCE.md` in that
directory. Activate only skills relevant to the current task. Do not install
software, send data externally, or deploy without appropriate authorization.
"""

HEADER = "---\ntrigger: always_on\n---\n"
GLOBAL_RULE = ".gemini/config/rules/global-behavior.md"
PROJECT_RULE = ".agents/rules/ai-setup-community.md"
MANIFEST = ".agents/ai-setup/PROJECT.json"
HOOK_CONFIG = ".gemini/config/hooks.json"
HOOK_DIR = ".local/share/ai-setup-community/hooks"
STATE = ".local/state/ai-setup-community/state.json"
REQUIRED = {
    "export-web": {"core", "web", "security"},
    "ai-app": {"core", "agent", "security"},
    "commercial-video": {"core", "media"},
    "business-docs": {"core", "business"},
}
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SKILL_TYPES = {".md", ".txt", ".json", ".yaml", ".yml"}
PRIVATE = re.compile(
    r"^(?:\.git|\.env.*|\.ds_store|__pycache__|\.venv|\.ssh|\.aws|\.netrc|"
    r"credentials(?:\.json)?|auth\.json|id_(?:rsa|ed25519|ecdsa)|\.#.*|#.*#|"
    r".*(?:~|\.(?:key|pem|p12|pfx|pyc|tmp|temp|bak|backup|old|orig|swp|swo|log)))$", re.I)
LEAK = re.compile(
    r"/(?:users|home)/[^/\s]+|[a-z]:[\\/]+users[\\/]+[^\\/\s]+|"
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|"
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\b(?:gh[pousr]_|github_pat_|sk-(?:proj-)?|xox[baprs]-|AIza)[\w-]{12,}|"
    r"\b(?:[\w-]*_)?(?:api[_-]?key|password|passwd|secret(?:[_-]?key)?|token|access[_-]?key)"
    r"[\"']?\s*[:=]\s*[\"']?[^\s\"',}]{6,}|"
    r"\bBearer\s+[\w.-]{8,}", re.I)


def destination(base: Path, rel: str) -> Path:
    parts = Path(rel)
    if not parts.parts or parts.anchor or ".." in parts.parts or "\\" in rel or ":" in rel:
        raise ValueError(f"Invalid relative path: {rel}")
    return sync.checked(base / parts)


def read(rel: str) -> str:
    data = sync.snapshot(destination(ROOT, rel))
    if data is None:
        raise ValueError(f"Missing source: {rel}")
    return data.decode("utf-8").replace("\r\n", "\n")


def ids(values) -> bool:
    return (isinstance(values, list) and bool(values)
            and all(isinstance(v, str) and ID.fullmatch(v) for v in values)
            and len(set(values)) == len(values))


def schema_one(obj) -> bool:
    return isinstance(obj, dict) and type(obj.get("schema")) is int and obj["schema"] == 1


def catalog() -> dict:
    c = json.loads(read("catalog.json"), object_pairs_hook=sync.unique_object)
    if not schema_one(c) or set(c) != {"schema", "bundles", "profiles"}:
        raise ValueError("Invalid catalog schema")
    bundles, profiles = c["bundles"], c["profiles"]
    for mapping in (bundles, profiles):
        if not isinstance(mapping, dict) or not ids(list(mapping)):
            raise ValueError("Invalid catalog IDs")
    if not REQUIRED.keys() <= profiles.keys():
        raise ValueError("Missing required profile")
    for name, skills in bundles.items():
        if not ids(skills):
            raise ValueError(f"Invalid skills in bundle {name}")
    for name, profile in profiles.items():
        if (not isinstance(profile, dict) or not isinstance(profile.get("description"), str)
                or not profile["description"].strip() or not ids(profile.get("bundles"))
                or not REQUIRED.get(name, {"core"}) <= set(profile["bundles"]) <= bundles.keys()):
            raise ValueError(f"Invalid profile or missing required bundles: {name}")
    return c


def bundle_names(names: list[str], config=None) -> list[str]:
    bundles = (config or catalog())["bundles"]
    result = {}
    for name in names:
        if name not in bundles:
            raise ValueError(f"Unknown bundle: {name}. Choose from {', '.join(bundles)}")
        result.update(dict.fromkeys(bundles[name]))
    return list(result)


def validate_references(files: dict[str, str]) -> None:
    for rel, text in files.items():
        if not rel.endswith(".md"):
            continue
        refs = re.findall(r"\]\(([^)\s]+)\)|`((?:references|assets|scripts)/[^`]+)`", text)
        for link, code in refs:
            target = (link or code).split("#")[0]
            if not target or target.startswith(("https://", "http://", "mailto:")):
                continue
            candidate = (Path(rel).parent / target).as_posix()
            if ".." in Path(target).parts or candidate not in files:
                raise ValueError(f"Missing or unsafe reference in {rel}: {target}")


def skill_files(names: list[str]) -> dict[str, str]:
    result = {}
    for skill in bundle_names(names):
        src = destination(ROOT, f"skills/{skill}")
        if not src.is_dir():
            raise ValueError(f"Missing skill: {skill}")
        files = {}
        pending = [src]
        while pending:
            for path in sorted(pending.pop().iterdir()):
                sync.checked(path)
                if PRIVATE.fullmatch(path.name) or path.name.startswith("."):
                    continue
                if path.is_dir():
                    pending.append(path)
                elif path.suffix.lower() in SKILL_TYPES:
                    rel = path.relative_to(src).as_posix()
                    text = read(f"skills/{skill}/{rel}")
                    if "\0" in text or LEAK.search(text):
                        raise ValueError(f"Unsafe skill content: {skill}/{rel}")
                    files[rel] = text
        if not files.get("SKILL.md", "").strip():
            raise ValueError(f"Missing SKILL.md: {skill}")
        validate_references(files)
        result.update({f".agents/skills/{skill}/{rel}": text for rel, text in files.items()})
    return result


def write_new(base: Path, files: dict[str, str], dry_run: bool) -> tuple[int, int]:
    """Preflight the entire batch before creating any directories."""
    if not sync.checked(base).is_dir():
        raise ValueError("Choose an existing directory")
    changes = []
    conflicts = 0
    for rel, content in files.items():
        path = destination(base, rel)
        before = sync.snapshot(path)
        if before is None:
            changes.append(sync.Change(path, None, content.encode()))
            print(f"{'would create' if dry_run else 'planned'} {rel}")
        elif before == content.encode():
            print(f"unchanged {rel}")
        elif rel == "AGENTS.md":
            print("Preserved AGENTS.md. Review .agents/ai-setup/AGENTS-snippet.md.")
        else:
            conflicts += 1
            print(f"Conflict: {rel} differs. Existing file preserved.")
    if conflicts:
        print("Conflicts found. No files written.")
    elif not dry_run:
        sync.apply(changes)
    return len(changes), conflicts


def validate_manifest(raw: str) -> dict:
    obj = json.loads(raw, object_pairs_hook=sync.unique_object)
    config = catalog()
    if (not schema_one(obj) or set(obj) != {"schema", "profile", "bundles", "skills"}
            or not isinstance(obj["profile"], str) or obj["profile"] not in config["profiles"]
            or not ids(obj["bundles"]) or not ids(obj["skills"])):
        raise ValueError("Invalid project manifest")
    required = config["profiles"][obj["profile"]]["bundles"]
    if not set(required) <= set(obj["bundles"]) or obj["skills"] != bundle_names(obj["bundles"], config):
        raise ValueError("Project bundles or skills conflict with catalog")
    return obj


def project_files(profile: str, extra: list[str]) -> dict[str, str]:
    cfg = catalog()["profiles"][profile]
    bundles = list(dict.fromkeys(cfg["bundles"] + extra))
    files = {
        "AGENTS.md": POINTER,
        PROJECT_RULE: HEADER + "\nSee AGENTS.md and .agents/ai-setup/WORKFLOW.md for project instructions.\n",
        ".agents/ai-setup/AGENTS-snippet.md": POINTER,
        MANIFEST: json.dumps({"schema": 1, "profile": profile, "bundles": bundles,
                              "skills": bundle_names(bundles)}, indent=2) + "\n",
    }
    for name in ("WORKFLOW.md", "BRIEF.md", "ACCEPTANCE.md"):
        files[f".agents/ai-setup/{name}"] = read(f"workflows/{profile}/{name}")
    files.update(skill_files(bundles))
    return files


def init_project(args) -> int:
    files = project_files(args.profile, args.bundle)
    existing = sync.snapshot(destination(args.project, MANIFEST))
    if existing is not None:
        requested = json.loads(files[MANIFEST])
        try:
            current = validate_manifest(existing.decode())
        except ValueError as exc:
            raise ValueError(f"Conflict: {MANIFEST}: {exc}. No files written.") from exc
        if current != requested:
            print(f"Conflict: {MANIFEST}. No files written.")
            for key in ("profile", "bundles", "skills"):
                if current[key] != requested[key]:
                    print(f"{key}: {current[key]} -> {requested[key]}")
            return 1
        del files[MANIFEST]  # Preserve equivalent formatting.
    _, conflicts = write_new(args.project, files, args.dry_run)
    if not conflicts:
        print("Review .agents/ai-setup/BRIEF.md and ACCEPTANCE.md before starting.")
    return int(bool(conflicts))


def validate_rule(text: str) -> None:
    header, separator, body = text.partition("\n---\n")
    if (header != "---\ntrigger: always_on" or not separator or not body.strip()
            or body.lstrip().startswith("---") or "\0" in text):
        raise ValueError("Invalid Antigravity frontmatter or empty rule body")


def rules_files(agent: str) -> dict[str, str]:
    common = read("rules/common.md")
    files = {}
    if agent in ("codex", "all"):
        files[".codex/AGENTS.md"] = common + "\n" + read("rules/codex.md")
    if agent in ("antigravity", "all"):
        compiled = HEADER + "\n" + common + "\n" + read("rules/antigravity.md")
        validate_rule(compiled)
        files[GLOBAL_RULE] = compiled
    if any(len(text.encode()) > MAX_RULE_BYTES for text in files.values()):
        raise ValueError("Compiled rules exceed context budget")
    return files


def codex_dir(home: Path) -> Path:
    custom = os.environ.get("CODEX_HOME")
    if custom and not Path(custom).is_absolute():
        raise ValueError("CODEX_HOME must be absolute")
    return sync.checked(Path(custom) if custom else home / ".codex")


def rule_targets(home: Path, agent: str) -> dict[Path, bytes]:
    targets = {}
    for rel, content in rules_files(agent).items():
        path = destination(home, rel) if rel == GLOBAL_RULE else destination(codex_dir(home), "AGENTS.md")
        targets[path] = content.encode()
    return targets


def sync_rules(args) -> int:
    home = sync.checked(args.home)
    if not home.is_dir():
        raise ValueError("Choose an existing home directory")
    plan = sync.plan(rule_targets(home, args.agent), destination(home, STATE),
                     restore_deleted=args.restore_deleted)
    for path, action in plan.actions.items():
        suffix = " (restore)" if action == "LOCAL_DELETED" and args.restore_deleted else ""
        print(f"{action} {path}{suffix}")
    if plan.conflicts:
        print("Conflict: " + ", ".join(plan.conflicts) + ". No files written.")
        return 1
    if not args.dry_run:
        plan.apply()
    return 0


PRE = "ai-setup-community-pre-tool-guard"
STOP = "ai-setup-community-stop-syntax-gate"
MATCHER = "run_command|read_file|view_file|edit_file|write_file"


def hook_files(home: Path | None) -> dict[str, str]:
    """Validate the portable contract, then render only for an installation."""
    config = json.loads(read("hooks/hooks.json"), object_pairs_hook=sync.unique_object)
    pre = {"type": "command", "script": "pre_tool_guard.py", "timeout": 5}
    stop = {"type": "command", "script": "stop_syntax_gate.py", "timeout": 8}
    expected = {
        PRE: {"enabled": True, "PreToolUse": [{"matcher": MATCHER, "hooks": [pre]}]},
        STOP: {"enabled": True, "Stop": [stop]},
    }
    if json.dumps(config, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("Invalid hooks.json contract: check PreToolUse matcher and flat Stop array")
    files = {}
    for handler in (pre, stop):
        script = handler["script"]
        rel = f"{HOOK_DIR}/{script}"
        files[rel] = read(f"hooks/{script}")
        compile(files[rel], script, "exec", dont_inherit=True)
        if home is not None:
            del handler["script"]
            handler["command"] = shlex.join([sys.executable, str(destination(home, rel))])
    files[HOOK_CONFIG] = json.dumps(expected, indent=2) + "\n"
    return files


def check_source() -> None:
    c = catalog()
    skill_files(list(c["bundles"]))
    for profile in c["profiles"]:
        files = project_files(profile, [])
        validate_rule(files[PROJECT_RULE])
        validate_manifest(files[MANIFEST])
    rules_files("all")
    hook_files(None)


def public_check() -> None:
    # Local bytecode caches are expected after running Python. Never exempt
    # tracked cache files, including those force-added despite .gitignore.
    has_index = (ROOT / ".git").exists() and shutil.which("git")
    if has_index:
        tracked = subprocess.check_output(
            ["git", "ls-files", "--cached", "-z"], cwd=ROOT, timeout=10)
        for item in tracked.split(b"\0"):
            if any(PRIVATE.fullmatch(part) for part in Path(os.fsdecode(item)).parts):
                raise ValueError("Disallowed path in Git index")
    pending = [ROOT]
    while pending:
        for path in sorted(pending.pop().iterdir()):
            if path == ROOT / ".git":
                continue
            sync.checked(path)
            rel = path.relative_to(ROOT).as_posix()
            if path.name == "__pycache__" and path.is_dir() and has_index:
                continue
            if PRIVATE.fullmatch(path.name):
                raise ValueError(f"Disallowed public path: {rel}")
            if path.is_dir():
                pending.append(path)
                continue
            allowed = SKILL_TYPES if rel.startswith("skills/") else SKILL_TYPES | {".py"}
            if path.suffix.lower() not in allowed and rel not in ("LICENSE", ".gitignore"):
                raise ValueError(f"Disallowed public file: {rel}")
            text = read(rel)
            if "\0" in text or LEAK.search(text):
                raise ValueError(f"Possible secret, personal path or binary in {rel}")
    check_source()


def check_project(project: Path) -> None:
    raw = sync.snapshot(destination(project, MANIFEST))
    if raw is None:
        raise ValueError("Project is not initialized")
    config = validate_manifest(raw.decode())
    expected = project_files(config["profile"], config["bundles"])
    installed = {}
    for rel in expected:
        data = sync.snapshot(destination(project, rel))
        if not data or not data.strip():
            raise ValueError(f"Missing or empty project file: {rel}")
        installed[rel] = data.decode().replace("\r\n", "\n")
    validate_rule(installed[PROJECT_RULE])
    validate_references({k: v for k, v in installed.items() if k.startswith(".agents/skills/")})
    for directory in (".agents/rules", ".gemini/rules"):
        for path in destination(project, directory).glob("*.md"):
            text = sync.snapshot(path).decode().replace("\r\n", "\n")
            if text.removeprefix(HEADER).strip() == installed["AGENTS.md"].strip() or (
                    directory == ".gemini/rules" or text == HEADER + "\n" + POINTER):
                print(f"Warning: duplicate rule loading risk with AGENTS.md and {directory}/{path.name}")
    print(f"Project {config['profile']}: entrypoints and {len(config['skills'])} skills OK")


def check_hooks(home: Path) -> None:
    raw = sync.snapshot(destination(home, HOOK_CONFIG))
    scripts = hook_files(home)
    rendered = json.loads(scripts.pop(HOOK_CONFIG))
    if raw is None:
        if any(sync.snapshot(destination(home, rel)) is not None for rel in scripts):
            raise ValueError("Hook scripts installed without hooks.json")
        print("Antigravity hooks: not installed (optional)")
        return
    config = json.loads(raw, object_pairs_hook=sync.unique_object)
    if not isinstance(config, dict) or any(
            json.dumps(config.get(key), sort_keys=True) != json.dumps(value, sort_keys=True)
            for key, value in rendered.items()):
        raise ValueError("Installed hooks.json contract or command drift")
    for rel, content in scripts.items():
        if sync.snapshot(destination(home, rel)) != content.encode():
            raise ValueError(f"Missing or modified hook: {rel}")
    print("Antigravity hooks: contract and scripts OK")


def doctor(project: Path | None, home: Path) -> int:
    check_source()
    print(f"AI Setup Community {VERSION}: catalog, references, rules and hook contract OK")
    for program in ("git", "python3", "node", "npm"):
        print(f"{program}: {'available' if shutil.which(program) else 'not found (optional for setup)'}")
    baseline = sync.baselines(sync.snapshot(destination(home, STATE)))
    if sync.snapshot(destination(codex_dir(home), "AGENTS.override.md")):
        print("Warning: AGENTS.override.md shadows Codex AGENTS.md")
    issues = []
    for path, compiled in rule_targets(home, "all").items():
        data = sync.snapshot(path)
        if data is None:
            if sync.state_key(path) in baseline:
                issues.append(f"Missing installed rule: {path.name}")
            else:
                print(f"{path.name}: not installed (optional)")
            continue
        if path.name == "global-behavior.md":
            try:
                validate_rule(data.decode())
            except ValueError as exc:
                issues.append(str(exc))
        if data != compiled:
            issues.append(f"Global rule drift: {path.name}")
        else:
            print(f"{path.name}: up to date")
    if sync.snapshot(destination(home, ".gemini/config/rules/ai-setup-community.md")) is not None:
        print("Warning: legacy Antigravity rule may duplicate global-behavior.md. Review manually.")
    check_hooks(home)
    if project:
        check_project(project)
    for issue in issues:
        print(f"Error: {issue}")
    return int(bool(issues))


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
    init.add_argument("--dry-run", "--preview-migration", action="store_true")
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
    sync_parser = rs.add_parser("sync")
    sync_parser.add_argument("--agent", choices=["codex", "antigravity", "all"], default="all")
    sync_parser.add_argument("--home", type=Path, default=Path.home())
    sync_parser.add_argument("--dry-run", action="store_true")
    sync_parser.add_argument("--restore-deleted", action="store_true")
    subs.add_parser("public-check")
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
    try:
        args = parser().parse_args(argv)
        if args.cmd == "public-check":
            public_check()
            print("Public hygiene, catalog and hook contracts OK")
            return 0
        if args.cmd == "project":
            if args.action == "list":
                for key, data in catalog()["profiles"].items():
                    print(f"{key:20s} {data['description']} ({', '.join(data['bundles'])})")
                return 0
            return init_project(args)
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
            return sync_rules(args)
        if args.cmd == "hooks":
            if os.name == "nt":
                raise ValueError("Native hook installation is experimental on macOS/Linux only")
            home = sync.checked(args.home)
            _, conflicts = write_new(home, hook_files(home), args.dry_run)
            print("Hooks are experimental; validate actual client behavior. They are not a security sandbox.")
            return 1 if conflicts else 0
        if args.cmd == "doctor":
            return doctor(args.project.absolute() if args.project else None, args.home.absolute())
    except (OSError, ValueError, KeyError, TypeError, SyntaxError, RecursionError, subprocess.SubprocessError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
