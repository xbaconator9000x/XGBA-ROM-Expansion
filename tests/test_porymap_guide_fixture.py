import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import tempfile
import unittest

from xgba_porymap_overflow_fixture import add_native_guide


class GuideFixture(unittest.TestCase):
    def test_guide_and_gift_use_stock_emerald_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            room = root / "data/maps/XgbaCedarRoom"
            room.mkdir(parents=True)
            source = room / "scripts.inc"
            source.write_text("XgbaCedarRoom_MapScripts::\n\t.byte 0\n")
            map_json = room / "map.json"
            map_json.write_text('{"object_events": [], "warp_events": [{"x": 6}]}')
            add_native_guide(root)
            row = json.loads(map_json.read_text())
            self.assertEqual(row["warp_events"], [{"x": 6}])
            guide, = row["object_events"]
            self.assertEqual(guide["script"], "XgbaCedarRoom_Guide")
            script = source.read_text()
            self.assertIn(guide["script"] + "::", script)
            self.assertLess(script.index("goto_if_set FLAG_UNUSED_0x91F"), script.index("giveitem ITEM_NEST_BALL"))
            self.assertLess(script.index("goto_if_eq VAR_RESULT, FALSE"), script.index("setflag FLAG_UNUSED_0x91F"))
            with self.assertRaisesRegex(ValueError, "refusing to overwrite"):
                add_native_guide(root)
            self.assertEqual(script, source.read_text())
