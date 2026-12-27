"""Optional private owner acceptance from actual R84 normal Saves, no ROMs."""
import os
import unittest
from pathlib import Path
from xgba_tardis_opening_three import snapshot, FR_LAYOUT
from xgba_ghost_foreign_squirtle import project_squirtle, restore_squirtle
from xgba_tardis_party import unpack_record, u16, u32

@unittest.skipUnless(os.getenv("XGBA_R84_FR_SAVE") and os.getenv("XGBA_R84_GG_SAVE"),
                     "private native R84 saves not supplied")
class SquirtleElementalReceipts(unittest.TestCase):
    def test_real_native_progress_and_inverse(self):
        fr = Path(os.environ["XGBA_R84_FR_SAVE"]).read_bytes()
        gg = Path(os.environ["XGBA_R84_GG_SAVE"]).read_bytes()
        _, _, who, party = snapshot(fr, FR_LAYOUT, 0x38)
        _, _, other, guest = snapshot(gg, FR_LAYOUT, 0x38)
        self.assertEqual(who, other)
        self.assertEqual(len(party), 1)
        self.assertEqual(len(guest), 2)
        origin = party[0]
        native = next(c for c in guest if unpack_record(c)[:2] == unpack_record(origin)[:2])
        self.assertEqual(u16(unpack_record(project_squirtle(origin))[2]["G"], 0), 442)
        canonical = restore_squirtle(origin, native)
        blocks = unpack_record(canonical)[2]
        self.assertEqual(u16(blocks["G"], 0), 7)
        self.assertEqual(u32(blocks["G"], 4), 318)
        self.assertEqual(canonical[84], 8)
        self.assertEqual(unpack_record(canonical)[:2], unpack_record(origin)[:2])
