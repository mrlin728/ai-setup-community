from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ai_setup
import sync_core as sync


class SyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.state = self.home / "state.json"
        self.a = self.home / "a"
        self.b = self.home / "nested/b"

    def test_three_way_matrix(self):
        cases = [
            (None, None, "CREATE"), (None, "old", "CONFLICT"),
            (None, "new", "UNCHANGED"), ("old", "old", "UPGRADE"),
            ("old", "new", "UNCHANGED"), ("new", "new", "UNCHANGED"),
            ("new", "edit", "KEEP_LOCAL"), ("old", "edit", "CONFLICT"),
            ("old", None, "LOCAL_DELETED"), ("new", None, "LOCAL_DELETED"),
        ]
        for base, local, action in cases:
            self.assertEqual(sync.compare(base, local, "new"), action)

    def test_state_follows_only_applied_or_matching_content(self):
        self.a.write_bytes(b"one")
        sync.plan({self.a: b"one"}, self.state).apply()
        self.assertFalse(sync.plan({self.a: b"one"}, self.state).changes)
        sync.plan({self.a: b"two"}, self.state).apply()
        self.assertEqual(self.a.read_bytes(), b"two")
        original = self.state.read_bytes()
        self.a.write_bytes(b"edit")
        keep = sync.plan({self.a: b"two"}, self.state)
        self.assertEqual(keep.actions[self.a], "KEEP_LOCAL")
        keep.apply()
        blocked = sync.plan({self.b: b"new", self.a: b"three"}, self.state)
        self.assertIn("+1 -1 lines", blocked.conflicts[0])
        self.assertNotIn("edit", blocked.conflicts[0])
        with self.assertRaisesRegex(ValueError, "base=.*local=.*target="):
            blocked.apply()
        self.assertEqual(self.state.read_bytes(), original)
        self.assertEqual(self.a.read_bytes(), b"edit")
        self.assertFalse(self.b.parent.exists())
        sync.plan({self.a: b"edit"}, self.state).apply()
        sync.plan({self.a: b"next"}, self.state).apply()
        self.assertEqual(self.a.read_bytes(), b"next")

    def test_rollback_on_state_publish_failure(self):
        sync.plan({self.a: b"old"}, self.state).apply()
        previous = self.state.read_bytes()
        replace = os.replace

        def fail_state(src, dst):
            if dst == self.state:
                raise OSError("injected failure")
            replace(src, dst)

        with patch("sync_core.os.replace", side_effect=fail_state), self.assertRaises(OSError):
            sync.plan({self.a: b"update", self.b: b"create"}, self.state).apply()
        self.assertEqual(self.a.read_bytes(), b"old")
        self.assertEqual(self.state.read_bytes(), previous)
        self.assertEqual(set(self.home.iterdir()), {self.a, self.state})

    def test_concurrent_edit_aborts_and_rolls_back(self):
        work = sync.plan({self.b: b"create", self.a: b"create"}, self.state)
        self.a.write_bytes(b"user")
        with self.assertRaisesRegex(ValueError, "Changed during sync"):
            work.apply()
        self.assertEqual(list(self.home.iterdir()), [self.a])
        self.assertEqual(self.a.read_bytes(), b"user")

    def test_bad_state_blocks_writes(self):
        for invalid in (b"{", b"[]", b'{"schema":1,"files":{"bad":"hash"}}',
                        b'{"schema":1,"files":{},"files":{}}'):
            self.state.write_bytes(invalid)
            with self.assertRaises(ValueError):
                sync.plan({self.a: b"test"}, self.state).apply()
            self.assertFalse(self.a.exists())

    def test_state_collision_and_link_rejected(self):
        with self.assertRaises(ValueError):
            sync.plan({self.state: b"no"}, self.state)
        try:
            self.state.symlink_to(self.b)
        except OSError:
            self.skipTest("Symlinks unavailable")
        with self.assertRaises(ValueError):
            sync.plan({self.a: b"no"}, self.state)
        self.assertFalse(self.a.exists())
        self.assertFalse(self.b.exists())

    def test_cli_upgrade_conflict_delete_and_restore(self):
        rule = self.home / "codex/AGENTS.md"
        args = ["rules", "sync", "--home", str(self.home), "--agent", "codex"]
        source = {".codex/AGENTS.md": "one"}
        output = StringIO()
        with patch.dict(os.environ, CODEX_HOME=str(rule.parent)), redirect_stdout(output), \
                patch.object(ai_setup, "rules_files", return_value=source):
            self.assertEqual(ai_setup.main(args + ["--dry-run"]), 0)
            self.assertFalse(list(self.home.iterdir()))
            self.assertEqual(ai_setup.main(args), 0)
            source[".codex/AGENTS.md"] = "two"
            self.assertEqual(ai_setup.main(args), 0)
            self.assertEqual(rule.read_bytes(), b"two")
            rule.write_bytes(b"user")
            self.assertEqual(ai_setup.main(args), 0)
            source[".codex/AGENTS.md"] = "three"
            self.assertEqual(ai_setup.main(args), 1)
            self.assertEqual(rule.read_bytes(), b"user")
            rule.unlink()
            self.assertEqual(ai_setup.main(args), 0)
            self.assertFalse(rule.exists())
            self.assertEqual(ai_setup.main(args + ["--restore-deleted"]), 0)
            self.assertEqual(rule.read_bytes(), b"three")
        for action in ("CREATE", "UPGRADE", "KEEP_LOCAL", "CONFLICT", "LOCAL_DELETED"):
            self.assertIn(action, output.getvalue())
