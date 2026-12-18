#!/usr/bin/env python3
"""Bounded working-tree syntax check. Never execute project code."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

PASS, FAIL, SKIPPED, ERROR = "PASS", "FAIL", "SKIPPED", "ERROR"
MAX_FILES = 30
MAX_BYTES = 512 * 1024
BUDGET = 5.0  # Leave headroom below the handler's 8 second limit.


def invalid_constant(_):
    raise ValueError("Non-JSON constant")


def safe_name(name):
    return re.sub(r"[^A-Za-z0-9_./-]", "_", name)[:64]


def changed_syntax(cwd):
    deadline = time.monotonic() + BUDGET

    def git(folder, *args):
        return subprocess.check_output(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(folder), *args],
            stderr=subprocess.DEVNULL, timeout=max(0.01, deadline - time.monotonic()))

    try:
        root = Path(os.fsdecode(git(cwd, "rev-parse", "--show-toplevel").rstrip(b"\r\n"))).resolve()
        status = git(root, "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all")
    except FileNotFoundError:
        return SKIPPED, "Git unavailable"
    except subprocess.CalledProcessError:
        return ERROR, "Git failed or cwd is outside a work tree"
    except (OSError, ValueError, subprocess.SubprocessError):
        return ERROR, "Git unavailable or timed out"

    errors = []
    skips = set()
    examined = 0
    for entry in status.split(b"\0"):
        if time.monotonic() >= deadline:
            skips.add("time limit")
            break
        name = os.fsdecode(entry[3:])
        if not name.endswith((".py", ".json")):
            continue
        if examined >= MAX_FILES:
            skips.add("file count limit")
            break
        path = root / name
        try:
            if (Path(name).anchor or ".." in Path(name).parts or path.resolve() != path):
                skips.add("unsafe path")
                continue
            if not path.is_file():
                continue  # Deleted in the working tree.
            examined += 1
            with path.open("rb") as stream:
                content = stream.read(MAX_BYTES + 1)
            if len(content) > MAX_BYTES:
                skips.add("file size limit")
                continue
            if name.endswith(".py"):
                compile(content, "<working tree>", "exec", dont_inherit=True)
            else:
                json.loads(content.decode("utf-8"), parse_constant=invalid_constant)
        except (ValueError, SyntaxError, OverflowError, RecursionError):
            errors.append(safe_name(name))
        except (OSError, RuntimeError):
            skips.add("unreadable file")
    detail = "Skipped: " + ", ".join(sorted(skips)) if skips else ""
    if errors:
        return FAIL, ("Fix syntax errors: " + ", ".join(errors[:6]) + " " + detail).strip()
    return (SKIPPED, detail) if skips else (PASS, "")


def check(payload):
    if not isinstance(payload, dict):
        return ERROR, "Invalid event"
    if payload.get("continuationActive") or payload.get("terminationReason") not in (None, "", "NO_TOOL_CALL"):
        return SKIPPED, "Continuation or unrelated termination"
    cwd = payload.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        return ERROR, "Missing working directory"
    return changed_syntax(cwd)


def evaluate(payload):
    status, detail = check(payload)
    if status == FAIL:
        return {"decision": "continue", "reason": detail[:512]}
    if status != PASS:
        print(f"{status}: {detail}", file=sys.stderr)
    return {}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
    except (ValueError, RecursionError):
        payload = None
    print(json.dumps(evaluate(payload)))
