import os
from pathlib import Path
import struct
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_tardis_johto_avatar import *

class AvatarTest(unittest.TestCase):
    def test_wrong_rom_refused(self):
        with self.assertRaises(ValueError): import_gold(b"wrong",b"wrong")
    def test_native_frame_geometry(self):
        sheets={n:(w,h,f) for n,s,t,w,h,f in SHEETS}
        self.assertEqual(sheets["walking"],(16,32,9))
        self.assertEqual(sheets["running"],(16,32,9))
        self.assertEqual(sheets["battle_back"],(64,64,4))
    @unittest.skipUnless(os.getenv("XGBA_AVATAR_HNS") and os.getenv("XGBA_AVATAR_EE"),"requires exact local private cartridges")
    def test_real_byte_exact_import(self):
        hns=Path(os.environ["XGBA_AVATAR_HNS"]).read_bytes()
        ee=Path(os.environ["XGBA_AVATAR_EE"]).read_bytes()
        got=import_gold(hns,ee)
        self.assertEqual(len(got),len(ee))
        for name,s,t,n in spans():
            with self.subTest(name=name): self.assertEqual(got[t:t+n],hns[s:s+n])
        self.assertEqual(struct.unpack_from("<I",got,FRONT_PAL_PTR)[0],OLD_PAL)
        self.assertEqual(struct.unpack_from("<I",got,BACK_PAL_PTR)[0],FREE_PAL)
        expected=bytearray(ee)
        for _,s,t,n in spans():expected[t:t+n]=hns[s:s+n]
        struct.pack_into("<I",expected,BACK_PAL_PTR,FREE_PAL)
        self.assertEqual(got,expected)
        damaged=bytearray(ee);damaged[0]^=1
        with self.assertRaises(ValueError):import_gold(hns,damaged)

if __name__=="__main__": unittest.main()
