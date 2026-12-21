"""Authoring data is never staged in place, even when a build is killed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if TOOLS.is_dir():
    sys.path.insert(0, str(TOOLS))

from xgba_porymap_snapshot import creator_snapshot


class Snapshot(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.root = self.temp / "author"
        self.root.mkdir()
        self.git("init", "-q")
        self.grid = Path("data/layouts/Room/map.bin")
        self.put(self.grid, b"base grid")
        self.put("src/fieldmap.c", b"real field code")
        self.put("src/field_control_avatar.c", b"real avatar code")
        self.put("data/deleted.json", b"tracked old file")
        self.put(".gitignore", b"build/\n*.gba\n*.sav\n")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "base")
        self.revision = self.git("rev-parse", "HEAD").decode().strip()
        self.put(self.grid, b"editor grid")
        self.put("data/maps/Room/map.json", b'{"object_events": [{"x": 7}]}')
        (self.root / "data/deleted.json").unlink()
        self.put("build/game.gba", b"local artifact")
        self.put("local.sav", b"local artifact")
        self.put("notes.txt", b"not authoring data")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args])

    def put(self, relative, data):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def author_files(self):
        return {p.relative_to(self.root): p.read_bytes()
                for p in self.root.rglob("*") if p.is_file() and ".git" not in p.parts}

    def test_saved_edits_transferred_without_build_products(self):
        original = self.author_files()
        with creator_snapshot(self.root, revision=self.revision) as (snapshot, check):
            self.assertEqual((snapshot / self.grid).read_bytes(), b"editor grid")
            self.assertEqual(json.loads((snapshot / "data/maps/Room/map.json").read_bytes())["object_events"][0]["x"], 7)
            for path in ("data/deleted.json", "build", "local.sav", "notes.txt"):
                self.assertFalse((snapshot / path).exists(), path)
            (snapshot / self.grid).write_bytes(b"temporary compiler bytes")
            check()
            self.assertEqual(original, self.author_files())

    def test_editor_change_and_external_symlink_are_rejected(self):
        with creator_snapshot(self.root, revision=self.revision) as (_, check):
            self.put(self.grid, b"new editor grid")
            with self.assertRaisesRegex(ValueError, "project changed"):
                check()
        external = self.temp / "external"
        external.write_bytes(b"not a game file")
        (self.root / "data/link.bin").symlink_to(external)
        with self.assertRaisesRegex(ValueError, "symlink"):
            with creator_snapshot(self.root, revision=self.revision):
                self.fail("followed the symlink")

    def test_kill_during_measuring_stubs_leaves_authoring_files_unchanged(self):
        original = self.author_files()
        child = r"""
from pathlib import Path
from unittest.mock import patch
import sys, time
from xgba_porymap_snapshot import creator_snapshot
from xgba_porymap_auto_spill import Grid, STUB, stage_build
root, revision, ready = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
with creator_snapshot(root, revision=revision) as (snapshot, _):
    path = "data/layouts/Room/map.bin"
    grid = Grid(1, None, path, 1, 5, (snapshot/path).read_bytes())
    with patch("xgba_porymap_auto_spill.native_changes", return_value=("patched field", "patched avatar")):
        with stage_build(snapshot, [grid], [grid]):
            assert (snapshot/path).read_bytes() == STUB
            assert (snapshot/"src/fieldmap.c").read_text() == "patched field"
            ready.write_text(str(snapshot))
            while True:
                time.sleep(1)
"""
        env = dict(os.environ, TMPDIR=str(self.temp),
                   PYTHONPATH=os.pathsep.join(p for p in sys.path if p))
        ready = self.temp / "staged"
        proc = subprocess.Popen([sys.executable, "-c", child, str(self.root), self.revision, str(ready)],
                                env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 10
            while not ready.exists() and proc.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
            if not ready.exists():
                if proc.poll() is None:
                    self.fail("subprocess never reached staged compiler state")
                self.fail(proc.stderr.read().decode())
            proc.kill()  # SIGKILL: deliberately prevents cleanup/finally execution.
            self.assertEqual(proc.wait(timeout=5), -9)
            snapshot = Path(ready.read_text())
            self.assertEqual((snapshot / self.grid).read_bytes(), bytes(4))
            self.assertEqual((snapshot / "src/fieldmap.c").read_bytes(), b"patched field")
            self.assertEqual(self.author_files(), original)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
            proc.stderr.close()

    def test_cli_uses_only_snapshot_for_both_links_and_publication(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        import xgba_porymap_auto_spill as builder

        original = self.author_files()
        output = self.temp / "bundle"
        built = []

        def compile_copy(snapshot, grids, spill, jobs, cold, secondary):
            self.assertEqual(secondary, ())
            self.assertNotEqual(snapshot, self.root)
            self.assertEqual((snapshot / self.grid).read_bytes(), b"editor grid")
            self.assertEqual(self.author_files(), original)
            built.append(snapshot)
            # The tiny no-spill build can fold away its routing code; the
            # actual all-resident byte count, not the stub estimate, rules.
            return 165 if len(built) == 1 else 104

        def publish(project, destination, fixed, resident, spill, final, predicted, secondary):
            self.assertEqual(built, [project, project])
            self.assertEqual(destination, output)
            self.assertEqual((fixed, final, predicted), (165, 104, 104))
            self.assertFalse(resident or spill or secondary)
            return {"ok": True}

        with patch.object(sys, "argv", ["builder", "--source", str(self.root), "--output", str(output)]), \
             patch.object(builder, "creator_snapshot", side_effect=lambda r: creator_snapshot(r, revision=self.revision)), \
             patch("xgba_porymap_room_art.lower", return_value={}), \
             patch.object(builder, "discover", return_value=[]), \
             patch.object(builder, "compile_cart", side_effect=compile_copy), \
             patch.object(builder, "emit", side_effect=publish), redirect_stdout(StringIO()):
            builder.main()
        self.assertEqual(self.author_files(), original)
