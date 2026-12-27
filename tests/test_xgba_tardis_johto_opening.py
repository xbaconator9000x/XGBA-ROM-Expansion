import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from xgba_tardis_johto_opening_dialogue import install as hns_install
from xgba_tardis_johto_opening_fr import install as fr_install
from xgba_tardis_d_direct_hns import digest


class JohtoOpening(unittest.TestCase):
    def test_reject_unreviewed_native_inputs(self):
        with self.assertRaises(ValueError):
            fr_install(bytes(16))
        with self.assertRaises(ValueError):
            hns_install(bytes(16), b"{}")

    @unittest.skipUnless(os.getenv("XGBA_OPENING_HNS_WALK"), "owner-local H&S exact build required")
    def test_exact_approved_dialogue_changes_text_only(self):
        native = Path(os.environ["XGBA_OPENING_HNS_WALK"]).read_bytes()
        doc = (ROOT/"docs/resident-travel-checkpoints/D-dialogue-2026-12-26.json").read_bytes()
        output = hns_install(native, doc)
        self.assertEqual(digest(output), "b7f6666d6f3840571e36156f7673f96bfcb73ee55b483738f5017b84f3c285d1")
        self.assertEqual(output[:0x1ff0000], native[:0x1ff0000])
        self.assertEqual(sum(a != b for a,b in zip(output[0x1ff0000:0x1ffd000], native[0x1ff0000:0x1ffd000])), 10)

    @unittest.skipUnless(os.getenv("XGBA_OPENING_FR_MIXED"), "owner-local stock Kanto exact build required")
    def test_exact_old_saved_template_redirect(self):
        native = Path(os.environ["XGBA_OPENING_FR_MIXED"]).read_bytes()
        output = fr_install(native)
        self.assertEqual(digest(output), "63b0722746ad847c175c241dbb37d10d85c01e29019a655c765e628f11a26b47")
        self.assertEqual(output[:0xff0054], native[:0xff0054])
        self.assertEqual(output[0xff0059:], native[0xff0059:])


if __name__ == "__main__":
    unittest.main()
