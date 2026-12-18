"""Content-based three-way sync for regular files. No agent-specific policy."""
from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compare(base: str | None, local: str | None, target: str) -> str:
    """Compare hashes. An untracked, differing local file has no safe baseline."""
    if local is None:
        return "CREATE" if base is None else "LOCAL_DELETED"
    if local == target:
        return "UNCHANGED"
    if base == local:
        return "UPGRADE"
    if base == target:
        return "KEEP_LOCAL"
    return "CONFLICT"


def diff_summary(local: bytes, target: bytes) -> str:
    """Bound comparison work and avoid exposing file contents in CLI logs."""
    if max(len(local), len(target)) > 64 * 1024 or b"\0" in local or b"\0" in target:
        return f"{len(local)} -> {len(target)} bytes"
    before = local.splitlines(keepends=True)
    after = target.splitlines(keepends=True)
    same = sum(block.size for block in SequenceMatcher(None, before, after).get_matching_blocks())
    return f"local -> target: +{len(after) - same} -{len(before) - same} lines"


def checked(path: Path) -> Path:
    """Check every existing component without resolving away links."""
    if ".." in path.parts:
        raise ValueError(f"Parent traversal refused: {path}")
    path = path.absolute()
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            break
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Refusing link: {part}")
        if part != path and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Invalid parent: {part}")
    return path


def snapshot(path: Path) -> bytes | None:
    path = checked(path)
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError(f"Expected regular file: {path}")
        return path.read_bytes()
    except FileNotFoundError:
        return None


@dataclass(frozen=True)
class Change:
    path: Path
    before: bytes | None
    after: bytes


def apply(changes: list[Change]) -> None:
    """Stage beside each destination. Publish in order, undo in reverse on error."""
    paths = {checked(change.path) for change in changes}
    if len(paths) != len(changes):
        raise ValueError("Duplicate destination")
    created_dirs = []
    staged = []
    published = []
    temporary = []
    try:
        for change in changes:
            path = checked(change.path)
            for folder in reversed(path.parents):
                if not folder.exists():
                    folder.mkdir()
                    created_dirs.append(folder)
            checked(path)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                stage = Path(stream.name)
                temporary.append(stage)
                stream.write(change.after)
            backup = None
            if change.before is not None:
                # Keep the original inode (including permissions) for rollback.
                backup = stage.with_suffix(".rollback")
                os.link(path, backup)
                temporary.append(backup)
                stage.chmod(stat.S_IMODE(path.stat().st_mode) & 0o777)
            staged.append((change, stage, backup))

        for change, stage, backup in staged:
            path = checked(change.path)
            if snapshot(path) != change.before:
                raise ValueError(f"Changed during sync: {path}")
            if backup is None:
                os.link(stage, path)  # exclusive create, even if a writer races us
            else:
                os.replace(stage, path)
            published.append((path, backup))
    except BaseException:
        failures = []
        for path, backup in reversed(published):
            try:
                checked(path)
                if backup is None:
                    path.unlink()
                else:
                    os.replace(backup, path)
            except (OSError, ValueError):
                if backup:
                    temporary.remove(backup)
                failures.append(str(backup or path))
        if failures:
            raise OSError("Rollback needs manual recovery: " + ", ".join(failures))
        raise
    finally:
        for item in temporary:
            try:
                checked(item).unlink(missing_ok=True)
            except (ValueError, OSError):
                pass
        for folder in reversed(created_dirs):
            try:
                checked(folder).rmdir()
            except (ValueError, OSError):
                pass


def state_key(path: Path) -> str:
    # Switching destination roots must never transfer ownership to a new file.
    return digest(os.fsencode(os.path.normcase(path.absolute())))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def baselines(data: bytes | None) -> dict[str, str]:
    if data is None:
        return {}
    obj = json.loads(data, object_pairs_hook=unique_object)
    if (not isinstance(obj, dict) or set(obj) != {"schema", "files"} or type(obj.get("schema")) is not int
            or obj["schema"] != 1 or not isinstance(obj.get("files"), dict)):
        raise ValueError("Invalid sync state")
    files = obj["files"]
    for pair in files.items():
        if not all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) for v in pair):
            raise ValueError("Invalid sync hash")
    return files


@dataclass(frozen=True)
class Plan:
    actions: dict[Path, str]
    changes: list[Change]
    conflicts: list[str]

    def apply(self) -> None:
        if self.conflicts:
            raise ValueError("Conflict: " + ", ".join(self.conflicts))
        apply(self.changes)


def plan(targets: dict[Path, bytes], state: Path, *, restore_deleted: bool = False) -> Plan:
    state = checked(state)
    previous = snapshot(state)
    files = baselines(previous)
    updated = files.copy()
    actions = {}
    changes = []
    conflicts = []
    for path, content in targets.items():
        path = checked(path)
        if path == state or path in actions:
            raise ValueError("Duplicate target or collision with state file")
        key = state_key(path)
        base = files.get(key)
        before = snapshot(path)
        local = digest(before) if before is not None else None
        target = digest(content)
        action = compare(base, local, target)
        actions[path] = action
        if action == "CONFLICT":
            conflicts.append(f"{path.name} base={(base or 'untracked')[:12]} "
                             f"local={local[:12]} target={target[:12]} ({diff_summary(before, content)})")
        elif action in ("CREATE", "UPGRADE") or (action == "LOCAL_DELETED" and restore_deleted):
            changes.append(Change(path, before, content))
            updated[key] = target
        elif action == "UNCHANGED":
            updated[key] = target
    if conflicts:
        return Plan(actions, [], conflicts)
    if updated != files:
        data = json.dumps({"schema": 1, "files": updated}, sort_keys=True, indent=2)
        changes.append(Change(state, previous, (data + "\n").encode()))
    return Plan(actions, changes, [])
