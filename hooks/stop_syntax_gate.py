#!/usr/bin/env python3
"""Lightweight check for changed Python/JSON files. Does not execute project code."""
import ast
import json
from pathlib import Path
import subprocess
import sys

MAX_FILES = 30
MAX_BYTES = 512 * 1024


def changed_syntax(cwd):
    try:
        root = Path(subprocess.check_output(["git", "-C", str(cwd), "rev-parse", "--show-toplevel"], stderr=subprocess.DEVNULL, timeout=2, text=True).strip()).resolve()
        unstaged = subprocess.check_output(["git", "-C", str(root), "diff", "--name-only", "-z"], timeout=2)
        staged = subprocess.check_output(["git", "-C", str(root), "diff", "--cached", "--name-only", "-z"], timeout=2)
        tracked = unstaged + staged
        others = subprocess.check_output(["git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "-z"], timeout=2)
    except (OSError, subprocess.SubprocessError):
        return []
    errors = []
    names = dict.fromkeys((tracked + others).decode("utf-8", errors="replace").split("\0"))
    examined = 0
    for name in names:
        if not name:
            continue
        p = root / name
        if p.is_symlink() or not p.is_file() or p.suffix not in (".py", ".json") or not p.resolve().is_relative_to(root):
            continue
        if examined >= MAX_FILES:
            break
        examined += 1
        try:
            if p.stat().st_size > MAX_BYTES:
                continue
            content = p.read_text(encoding="utf-8")
            ast.parse(content) if p.suffix == ".py" else json.loads(content)
        except (OSError, ValueError, SyntaxError):
            errors.append(name)
    return errors


def evaluate(payload):
    if payload.get("continuationActive") or payload.get("terminationReason") not in (None, "", "NO_TOOL_CALL") or not payload.get("cwd"):
        return {}
    errors = changed_syntax(payload["cwd"])
    return {"decision": "continue", "reason": "Fix syntax errors: " + ", ".join(errors[:8])} if errors else {}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        print(json.dumps(evaluate(payload if isinstance(payload, dict) else {})))
    except (ValueError, TypeError):
        print("{}")
