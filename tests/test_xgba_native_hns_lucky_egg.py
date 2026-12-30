"""R168 exact original H&S level-matched native wild battle and cold evidence."""
import os,struct,unittest,zipfile
from pathlib import Path
from xgba_native_held_effects import review_hns_lucky_egg,HNS_CART,review_firered_lucky_egg
from test_xgba_hns_tm_native_policy import inspect,bank,digest

BUNDLE=os.getenv("XGBA_R164_NATIVE_BUNDLE")
PROOF=os.getenv("XGBA_R168_NATIVE_PROOF")
CONTROL="bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1"
EGG="91368b5d059e189bd8771862f9c03e79495726433d0fc6d41dbad4bdb45c8e3a"
CONTROL_SAVE="1ef668dda8043245e0559f7a33126b00f34c5e01e6d4e63cd4d60891e52df223"
EGG_SAVE="66ff09c1caeb3c20c23110136aca314b0ea98a335a9643c5b235332bc1b4b197"
def held(q):return struct.unpack_from("<H",q[3]["G"],2)[0]&1023
def xp(q):return struct.unpack_from("<I",q[3]["G"],4)[0]&0x1fffff
def medicine(raw):
    _,s=bank(raw);b,z=s[1],s[0];k=struct.unpack_from("<H",raw,z+0xac)[0]
    return tuple((i,q^k)for i,q in struct.iter_unpack("<HH",raw[b+0xe28:b+0xe28+4]) if i)
class NativeHnsLuckyEgg(unittest.TestCase):
    def test_refuse_unknown(self):
        with self.assertRaisesRegex(ValueError,"Exact original H&S"):review_hns_lucky_egg(b"bad")
    @unittest.skipUnless(BUNDLE,"optional exact owned donors")
    def test_review_native_counterpart_only(self):
        with zipfile.ZipFile(BUNDLE) as z:
            rom=z.read("campaigns/heart-soul.gba");fr=z.read("campaigns/firered.gba")
        self.assertEqual(digest(rom),HNS_CART)
        r=review_hns_lucky_egg(rom);rfr=review_firered_lucky_egg(fr)
        self.assertEqual((r["native_item_id"],r["native_hold_effect"],r["native_hold_parameter"]),(470,39,0))
        self.assertEqual((rfr["native_item_id"],rfr["native_hold_effect"]),(197,40))
        for x in (r,rfr):
            self.assertEqual(x["identity"],"held:LUCKY_EGG")
            self.assertEqual(x["xp_held"],x["xp_control"]*3//2)
            self.assertEqual((x["transfer_policy"],x["destination_behavior"]),("origin-local","native-unmapped"))
        self.assertNotEqual(r["origin_sha256"],rfr["origin_sha256"])
        self.assertNotEqual(r["record_sha256"],rfr["record_sha256"])
        with self.assertRaises(ValueError):review_hns_lucky_egg(fr)
    @unittest.skipUnless(PROOF,"optional exact owner-private native receipts")
    def test_saved_level2_pair_is_exact(self):
        p=Path(PROOF)
        names=("control-fixture.sav","egg-fixture.sav","control-lvl2-saved.sav","egg-final-saved.sav","control-lvl2-cold.sav","egg-final-cold.sav")
        cs,es,cf,ef,cc,ec=((p/n).read_bytes()for n in names)
        self.assertEqual(tuple(map(digest,(cs,es,cf,ef,cc,ec))),(CONTROL,EGG,CONTROL_SAVE,EGG_SAVE,CONTROL_SAVE,EGG_SAVE))
        self.assertEqual(cf,cc);self.assertEqual(ef,ec)
        a,b,c,d=map(inspect,(cs,es,cf,ef))
        self.assertEqual((a[0],b[0],c[0],d[0]),(5,5,6,6))
        self.assertEqual(tuple(map(held,(a,b,c,d))),(0,470,0,470))
        self.assertEqual(tuple(map(xp,(a,b,c,d))),(149,149,163,170))
        self.assertEqual(xp(d)-xp(b),(xp(c)-xp(a))*3//2)
        _,slots=bank(cs);k=slots[1];start=k+0x23c
        allow={start+28,start+29,start+34,start+35,k+0xff6,k+0xff7}
        self.assertTrue(all(x==y or i in allow for i,(x,y) in enumerate(zip(cs,es))))
        self.assertEqual(a[2][:28],b[2][:28]);self.assertEqual(a[2][80:],b[2][80:])
        self.assertEqual(a[2][:28],c[2][:28]);self.assertEqual(c[2][:28],d[2][:28])
        self.assertEqual(a[3]["M"],b[3]["M"]);self.assertEqual(c[3]["M"],d[3]["M"])
        self.assertEqual(c[3]["E"],d[3]["E"]);self.assertEqual(c[3]["A"],d[3]["A"])
        self.assertEqual(c[4:],d[4:])
        self.assertEqual(tuple(map(medicine,(cs,es,cf,ef))),(((28,1),),)*4)
        self.assertEqual((c[2][84],d[2][84]),(5,5))
        # Unforced encounters/paths may have different damage and friendship.
        self.assertEqual((c[2][86],d[2][86]),(12,13))
        self.assertEqual((c[3]["G"][9],d[3]["G"][9]),(70,71))
if __name__=="__main__":unittest.main()
