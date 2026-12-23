import os,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_hoenn_party import *
from xgba_tardis_party_transaction import split_native_save
class HoennParty(unittest.TestCase):
    def test_pocket_encrypted_roundtrip_and_duplicate_refusal(self):
        raw=bytearray(8192);slots={0:0,1:4096};struct.pack_into('<H',raw,0xac,0xf0e2)
        write_pocket(raw,slots,(0x80,4),((28,1),(616,2)))
        self.assertEqual(pocket(raw,slots,(0x80,4)),((28,1),(616,2)))
        with self.assertRaises(ValueError):write_pocket(raw,slots,(0x80,4),((28,1),(28,2)))
        struct.pack_into('<HH',raw,4096+0x80+8,616,3^0xf0e2)
        with self.assertRaises(ValueError):pocket(raw,slots,(0x80,4))
    def test_native_container(self):
        a=bytes(131072);b=bytes(range(16))
        self.assertEqual(split_native_save(a+b),(a,b))
        with self.assertRaises(ValueError):split_native_save(a+b+b)
    def test_pinned_native_layout(self):
        self.assertEqual((EE_PARTY_COUNT,EE_PARTY,EE_ITEMS,EE_TM),(0x234,0x238,(0x560,30),(0x690,64)))
        self.assertEqual((HNS_ITEMS,HNS_TM),((0xe28,1),(0xaa0,160)))
        self.assertEqual(sum(v for _,v in EE_LAYOUT[1:5]),15568)
    @unittest.skipUnless(all(os.getenv(k) for k in ('TARDIS_HNS_ORIGINAL','TARDIS_EE_ROM','TARDIS_HNS_SEEDED','TARDIS_EE_FIXTURE','TARDIS_EE_NATIVE_SAVED')),'local exact fixtures not supplied')
    def test_exact_fixture_native_roundtrip(self):
        hrom,erom,hseed,eseed,esaved=[Path(os.environ[k]) for k in ('TARDIS_HNS_ORIGINAL','TARDIS_EE_ROM','TARDIS_HNS_SEEDED','TARDIS_EE_FIXTURE','TARDIS_EE_NATIVE_SAVED')]
        h,e,proj=stage_hoenn(hrom,erom,hseed.read_bytes(),eseed.read_bytes())
        self.assertEqual(proj.escrow,(('tm:ROOST','single-use',1),))
        flash,_=split_native_save(esaved.read_bytes())
        out=reconcile_hoenn(hrom,erom,h,e,flash)
        self.assertEqual(digest(out),'59b0e3e29f840a172a64b0b8a07487cbae5858c013087ec999d4e8a568065e03')
        with self.assertRaises(ValueError):reconcile_hoenn(hrom,erom,h[:-1]+bytes([h[-1]^1]),e,flash)
if __name__=='__main__':unittest.main()
