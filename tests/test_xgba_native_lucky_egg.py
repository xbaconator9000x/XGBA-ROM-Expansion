"""R167: actual native FireRed held effect versus control, no transfer claim."""
import os,struct,unittest,zipfile
from pathlib import Path
from xgba_native_held_effects import review_firered_lucky_egg,FR_CART
from test_xgba_protect_native_policy_pair import inspect,digest
BUNDLE=os.getenv("XGBA_R164_NATIVE_BUNDLE")
PROOF=os.getenv("XGBA_R167_NATIVE_PROOF")
CONTROL_SEED="402999cadcbadce92e29b4d7f46cead69799ca9101d2ac0fe7d5ddfd84116105"
EGG_SEED="56b85fa0c3f20b910b8a1febc9e2274d45e3c421989e144edcb1525f6c9f320c"
CONTROL_SAVE="04ed72560d5145f4ed9218b2c9c38c0db27e9b71c7be71b7ebe4ff436bf046a3"
EGG_SAVE="cb3d07c8d476cfb668030db35758da811f9036fec5ca546b03158979875dbe66"
def items_and_money(raw,g):
    s=g[1];b,z=s[1],s[0];key=struct.unpack_from("<H",raw,z+0xf20)[0]
    slots=tuple((i,q^key)for i,q in struct.iter_unpack("<HH",raw[b+0x310:b+0x310+168]))
    assert all(bool(i)==bool(q) for i,q in slots)
    money=struct.unpack_from("<I",raw,b+0x290)[0]^struct.unpack_from("<I",raw,z+0xf20)[0]
    return tuple((i,q)for i,q in slots if i),money
def xp(a):return struct.unpack_from("<I",a[5]["G"],4)[0]
def held(a):return struct.unpack_from("<H",a[5]["G"],2)[0]
class NativeLuckyEgg(unittest.TestCase):
    def test_refuse_unknown_runtime(self):
        with self.assertRaisesRegex(ValueError,"Exact original FireRed"):review_firered_lucky_egg(b"bad")
    @unittest.skipUnless(BUNDLE,"optional exact original owner donor")
    def test_review_exact_native_item_metadata(self):
        with zipfile.ZipFile(BUNDLE) as z:rom=z.read("campaigns/firered.gba")
        self.assertEqual(digest(rom),FR_CART)
        r=review_firered_lucky_egg(rom)
        self.assertEqual((r["identity"],r["native_item_id"],r["native_hold_effect"],r["native_hold_parameter"]),("held:LUCKY_EGG",197,40,0))
        self.assertEqual((r["xp_control"],r["xp_held"]),(69,103))
        self.assertEqual((r["transfer_policy"],r["destination_behavior"]),("origin-local","native-unmapped"))
        b=bytearray(rom);b[-1]^=1
        with self.assertRaises(ValueError):review_firered_lucky_egg(bytes(b))
    @unittest.skipUnless(PROOF,"optional exact native Flash receipts")
    def test_actual_battle_and_independent_cold_pair(self):
        p=Path(PROOF)
        cs,es,cf,ef,cc,ec=((p/name).read_bytes() for name in
            ("control-fixture.sav","egg-fixture.sav","control-saved.sav","egg-saved.sav","control-cold.sav","egg-cold.sav"))
        self.assertEqual(tuple(map(digest,(cs,es,cf,ef,cc,ec))),(CONTROL_SEED,EGG_SEED,CONTROL_SAVE,EGG_SAVE,CONTROL_SAVE,EGG_SAVE))
        self.assertEqual(cf,cc);self.assertEqual(ef,ec)
        c0,e0,c1,e1=map(inspect,(cs,es,cf,ef))
        self.assertEqual((c0[0],e0[0],c1[0],e1[0]),(1,1,2,2))
        # Same actual starter record and story at fixture start: only item row
        # and its active checksum differ. Native Give performs the equip.
        self.assertEqual(c0[2:],e0[2:])
        off=e0[1][1]; allowed={*range(off+0x314,off+0x318),off+0xff6,off+0xff7}
        self.assertTrue(all(x==y or j in allowed for j,(x,y) in enumerate(zip(cs,es))))
        self.assertEqual(items_and_money(cs,c0),(((13,3),),3000))
        self.assertEqual(items_and_money(es,e0),(((13,3),(197,1)),3000))
        self.assertEqual(items_and_money(cf,c1),(((13,3),),3080))
        self.assertEqual(items_and_money(ef,e1),(((13,3),),3080))
        self.assertEqual(tuple(map(held,(c0,e0,c1,e1))),(0,0,0,197))
        self.assertEqual(tuple(map(xp,(c0,e0,c1,e1))),(135,135,204,238))
        self.assertEqual(xp(e1)-xp(e0),(xp(c1)-xp(c0))*3//2)
        self.assertEqual((c1[4][84],e1[4][84]),(6,7))
        self.assertEqual(c1[5]["A"],bytes.fromhex("21002d000000000023280000"))
        self.assertEqual(e1[5]["A"],bytes.fromhex("21002d004900000023280a00")) # native Leech Seed at level 7
        self.assertEqual(c1[5]["E"],e1[5]["E"])
        self.assertEqual(c1[5]["M"],e1[5]["M"])
        self.assertEqual(c1[4][:28],e1[4][:28]);self.assertEqual(c0[4][:28],c1[4][:28])
        self.assertEqual(c1[6:],e1[6:])
        self.assertEqual(c0[2:4],c1[2:4]);self.assertEqual(e0[2:4],e1[2:4])
if __name__=="__main__":unittest.main()
