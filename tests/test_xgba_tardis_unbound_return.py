import os,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_tardis_unbound_return import *
from xgba_tardis_unbound_frozen_diagnostic import warp

class NativeUnboundTests(unittest.TestCase):
    def test_wrong_donor_refused(self):
        with self.assertRaises(ValueError):build(b"wrong",Path("/nonexistent"),b"wrong")
        with self.assertRaises(ValueError):warp(b"wrong")
    def test_native_map_sites_and_delta(self):
        names={k:os.getenv("XGBA_UNBOUND_"+k) for k in ("ROM","ART","TOOLCHAIN")}
        if not all(names.values()):self.skipTest("requires exact local donor and approved local art")
        raw=Path(names["ROM"]).read_bytes();got=build(raw,Path(names["ART"]),request(Path(names["TOOLCHAIN"])))
        self.assertEqual(digest(got),"eb680915c0d6fb3ee886a564769bce0de4835ba473037c3c677d52144096b5e7")
        for group,num,h,e,o,c,x,y in SITES:
            p=u32(got,h+4)-GBA;q=u32(got,p+4)-GBA
            self.assertEqual(got[p],c+1);self.assertEqual(got[q:q+c*24],raw[o:o+c*24])
            self.assertEqual(struct.unpack_from("<hh",got,q+c*24+4),(x,y))
            self.assertEqual(got[q+c*24+1],234);self.assertEqual(got[e:e+20],raw[e:e+20])
        with self.assertRaises(ValueError):build(raw,Path(names["ART"]),b"tampered")
        with self.assertRaises(ValueError):build(got,Path(names["ART"]),request(Path(names["TOOLCHAIN"])))
    def test_diagnostic_warp(self):
        p=os.getenv("XGBA_UNBOUND_SAVE")
        if not p:self.skipTest("requires exact native fresh Save")
        raw=Path(p).read_bytes();got=warp(raw)
        self.assertEqual(digest(got),"c45942d60ff62077894af3114351fe9e1c46f1d8178f3d0133c03e447bf9ab4f")
        allowed={15*4096+9,*range(16*4096+12,16*4096+20),15*4096+0xff6,15*4096+0xff7,16*4096+0xff6,16*4096+0xff7}
        self.assertTrue(all(i in allowed for i,(a,b) in enumerate(zip(raw,got)) if a!=b))
if __name__=="__main__":unittest.main()
