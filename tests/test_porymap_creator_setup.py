from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_creator_setup import _checkout, _preflight


class CreatorSetupTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "Linux creator player")
    def test_preflight_names_missing_tools_before_fetch(self):
        from shutil import which
        with patch("xgba_creator_setup.shutil.which", side_effect=lambda name: None if name == "cmake" else which(name)):
            with self.assertRaisesRegex(ValueError, "cmake.*libsdl2-dev"):
                _preflight()

    def test_exact_pinned_checkout_reuses_only_untouched_patched_sources(self):
        def git(directory, *args):
            return subprocess.check_output(["git", "-C", directory, *args], stderr=subprocess.STDOUT)
        with tempfile.TemporaryDirectory(prefix="XGBA setup test ") as directory:
            root = Path(directory)
            upstream, build = root / "upstream", root / "build folder"
            upstream.mkdir()
            build.mkdir()
            git(upstream, "init", "-q")
            (upstream / "source.txt").write_text("original\n")
            git(upstream, "add", "source.txt")
            git(upstream, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "-qm", "original")

            class FakePatcher:
                PIN = git(upstream, "rev-parse", "HEAD").decode().strip()

                @staticmethod
                def apply(path):
                    (path / "source.txt").write_text("patched\n")

            with patch("xgba_creator_setup.UPSTREAM", upstream.as_uri()):
                source = _checkout(build, FakePatcher())
                self.assertEqual((source / "source.txt").read_text(), "patched\n")
                self.assertEqual(_checkout(build, FakePatcher()), source)
                (source / "source.txt").write_text("my important local work\n")
                with self.assertRaisesRegex(ValueError, "sources changed"):
                    _checkout(build, FakePatcher())
                self.assertEqual((source / "source.txt").read_text(), "my important local work\n")
                (source / "source.txt").write_text("patched\n")
                (source / "new.c").write_text("my extra source\n")
                with self.assertRaisesRegex(ValueError, "extra source files"):
                    _checkout(build, FakePatcher())
                self.assertTrue((source / "new.c").is_file())
