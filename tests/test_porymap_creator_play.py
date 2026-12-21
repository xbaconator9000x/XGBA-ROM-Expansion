from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
from xgba_porymap_auto_spill import Grid, emit


@unittest.skipUnless(sys.platform == "linux", "Linux creator player")
class CreatorPlayTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="XGBA play test ")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        project = root / "authoring project"
        project.mkdir()
        self.rom = b"test ROM bytes"
        (project / "pokeemerald.gba").write_bytes(self.rom)
        self.bundle = root / "output bundle"
        emit(project, self.bundle, len(self.rom), [],
             [Grid(0x2A, "MAP_XGBA_CEDAR_ROOM", "layout.bin", 2, 2, b"A" * 8)],
             len(self.rom), len(self.rom))
        self.save = self.bundle / "creator.sav"
        self.emulator = root / "fake emulator"
        self.emulator.write_text(f"""#!{sys.executable}
import hashlib, os, struct, sys
if sys.argv[1:] == ["--xgba-creator-abi"]:
    print("XGBA-CREATOR-SDL-1")
    sys.exit(0)
magic, pack, save, count, digest = struct.unpack("<4sIII32s", sys.stdin.buffer.read(48))
assert magic == b"XCP1" and count == 1
assert sys.argv[1:3] == ["-2", "--"]
with open(sys.argv[-1], "rb") as rom:
    assert hashlib.sha256(rom.read()).digest() == digest
slot, length, digest = struct.unpack("<HH32s", sys.stdin.buffer.read(36))
assert (slot, length) == (0x2a, 8) and not sys.stdin.buffer.read()
assert hashlib.sha256(os.read(pack, length)).digest() == digest
os.write(save, b'S' * 131072)
""")
        self.emulator.chmod(0o700)

    def launch(self):
        return subprocess.run([sys.executable, TOOLS / "xgba_creator.py", "play",
                               self.bundle, "--emulator", self.emulator],
                              text=True, capture_output=True, timeout=10)

    def test_verified_bundle_with_spaces_passes_only_the_described_grid_and_save(self):
        self.assertEqual((run := self.launch()).returncode, 0, run.stderr)
        self.assertEqual(self.save.read_bytes(), b"S" * 131072)
        self.assertEqual((self.bundle / "creator.gba").read_bytes(), self.rom)
        self.assertEqual((self.bundle / "creator-grid.bin").read_bytes(), b"A" * 8)

    def test_corruption_and_stock_player_are_rejected_before_creating_save(self):
        data = self.bundle / "creator-grid.bin"
        data.write_bytes(b"!" * 8)
        self.assertIn("differs at MAP_XGBA_CEDAR_ROOM", self.launch().stderr)
        self.assertFalse(self.save.exists())
        data.write_bytes(b"A" * 8)
        self.emulator.write_text("#!/bin/sh\nexit 0\n")
        self.assertIn("Stock mGBA cannot load the sidecar", self.launch().stderr)
        self.assertFalse(self.save.exists())

    def test_reopens_flashes_with_or_without_mgba_rtc_footer(self):
        for size in (131072, 131088):
            with self.subTest(size=size):
                original = b"B" * size
                self.save.write_bytes(original)
                self.assertEqual((run := self.launch()).returncode, 0, run.stderr)
                self.assertEqual(self.save.read_bytes()[131072:], original[131072:])

    def test_only_one_instance_and_no_linked_save(self):
        import fcntl
        with self.save.open("w+b") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIn("already open", self.launch().stderr)
        alt = self.bundle.parent / "other.sav"
        self.save.rename(alt)
        self.save.symlink_to(alt)
        self.assertEqual(self.launch().returncode, 1)
        self.assertEqual(alt.read_bytes(), b"")
        self.save.unlink()
        os.link(alt, self.save)
        self.assertIn("not an isolated", self.launch().stderr)
        self.assertEqual(alt.read_bytes(), b"")
