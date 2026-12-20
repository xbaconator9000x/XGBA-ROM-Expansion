import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import xgba_creator


class CreatorEntryTest(unittest.TestCase):
    def test_help_and_missing_project_have_plain_text_no_traceback(self):
        runner = [sys.executable, str(TOOLS / "xgba_creator.py")]
        with tempfile.TemporaryDirectory(prefix="project parent ") as root:
            folder = Path(root)
            help_run = subprocess.run(runner + ["build", "--help"], capture_output=True, text=True)
            self.assertEqual(help_run.returncode, 0)
            self.assertIn("folder opened in Porymap", help_run.stdout)
            failure = subprocess.run(runner + ["build", str(folder/"bad project"), str(folder/"new bundle")],
                                     capture_output=True, text=True)
            self.assertEqual(failure.returncode, 1)
            self.assertIn("Emerald project folder", failure.stderr)
            self.assertNotIn("Traceback", failure.stderr)
            self.assertFalse((folder / "new bundle").exists())

    def test_saved_project_paths_and_safe_defaults_reach_real_builder(self):
        with tempfile.TemporaryDirectory(prefix="project parent ") as path:
            root = Path(path)
            project, out = root / "source with spaces", root / "bundle with spaces"
            for f in ("Makefile", "data/layouts/layouts.json", "data/maps/map_groups.json"):
                p = project / f
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"saved project data")
            mock_stats = {"spilled_grid_count": 2, "measured_post_spill_bytes": 32768}
            with patch.object(xgba_creator.shutil, "which", return_value="/fake/tool"), \
                 patch("xgba_porymap_auto_spill.build_bundle", return_value=mock_stats) as builder, \
                 contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(xgba_creator.main(["build", str(project), str(out)]), 0)
                builder.assert_called_once_with(project, out, cold_recovery=True, cedar_native_guide=True, external_cedar_tiles=False, external_gallery_tiles=False, jobs=4)
                self.assertIn("2 external grids", output.getvalue())
            self.assertFalse(out.exists())
            self.assertEqual((project / "data/layouts/layouts.json").read_bytes(), b"saved project data")

    def test_gallery_option_reaches_builder_and_can_combine_with_cedar(self):
        with tempfile.TemporaryDirectory() as path:
            project, out = Path(path)/"project", Path(path)/"bundle"
            argv = ["build", str(project), str(out), "--external-gallery-tiles"]
            stats = {"spilled_grid_count": 0, "measured_post_spill_bytes": 100,
                     "external_secondary_bytes": 16000, "external_secondary_room": "MAP_XGBA_GALLERY_0000"}
            with patch.object(xgba_creator, "preflight"), \
                 patch("xgba_porymap_auto_spill.build_bundle", return_value=stats) as builder, \
                 contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(xgba_creator.main(argv), 0)
                builder.assert_called_once_with(project, out, cold_recovery=True,
                    cedar_native_guide=True, external_cedar_tiles=False, external_gallery_tiles=True, jobs=4)
                self.assertIn("16,000 external secondary graphics bytes for MAP_XGBA_GALLERY_0000", output.getvalue())
                self.assertEqual(xgba_creator.main(argv+["--external-cedar-tiles"]), 0)
                builder.assert_called_with(project, out, cold_recovery=True,
                    cedar_native_guide=True, external_cedar_tiles=True, external_gallery_tiles=True, jobs=4)
                self.assertEqual(builder.call_count, 2)

    def test_existing_bundle_is_never_rebuilt(self):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            project, out = folder / "project", folder / "previous build"
            out.mkdir()
            keep = out / "creator.gba"
            keep.write_bytes(b"existing file")
            for f in ("Makefile", "data/layouts/layouts.json", "data/maps/map_groups.json"):
                p = project / f
                p.parent.mkdir(parents=True, exist_ok=True)
                p.touch()
            with patch.object(xgba_creator, "build") as builder, \
                 contextlib.redirect_stderr(io.StringIO()) as output:
                self.assertEqual(xgba_creator.main(["build", str(project), str(out)]), 1)
                builder.assert_not_called()
                self.assertIn("new bundle folder", output.getvalue())
            self.assertEqual(keep.read_bytes(), b"existing file")

    def test_real_wrong_pin_refused_before_build(self):
        if sys.platform != "linux":
            self.skipTest("Linux creator preview")
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            project, out = folder / "unrelated repo", folder / "new bundle"
            project.mkdir()
            for f in ("Makefile", "data/layouts/layouts.json", "data/maps/map_groups.json"):
                p = project / f
                p.parent.mkdir(parents=True, exist_ok=True)
                p.touch()
            def git(*args):
                subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)
            git("init", "-q")
            git("add", ".")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "Wrong base")
            run = subprocess.run(
                [sys.executable, str(TOOLS / "xgba_creator.py"), "build", str(project), str(out)],
                capture_output=True, text=True,
            )
            self.assertEqual(run.returncode, 1)
            self.assertIn("Use the supported Emerald revision 79dd4369", run.stderr)
            self.assertNotIn("Traceback", run.stderr)
            self.assertFalse(out.exists())
