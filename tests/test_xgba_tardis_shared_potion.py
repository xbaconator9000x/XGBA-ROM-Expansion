import os,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_shared_potion import *

class SemanticTripTests(unittest.TestCase):
    def test_unsupported_name_and_save_refused(self):
        raw=b'\x00'*131072
        with self.assertRaisesRegex(ValueError,'unique valid'):checked_sections(raw,FR_LAYOUT)
        with self.assertRaisesRegex(ValueError,'Unsupported trainer'):identity(raw,0)

    @unittest.skipUnless(all(os.getenv(n) for n in ('TARDIS_HNS_ROM','TARDIS_FR_ROM','TARDIS_HNS_FIXTURE','TARDIS_FR_FIXTURE')),'Exact local fictional fixtures required')
    def test_reviewed_fixture_stage_and_fail_closed(self):
        hrom=Path(os.environ['TARDIS_HNS_ROM']);from_roman=Path(os.environ['TARDIS_FR_ROM'])
        a=Path(os.environ['TARDIS_HNS_FIXTURE']).read_bytes();b=Path(os.environ['TARDIS_FR_FIXTURE']).read_bytes()
        h,f,who=stage_forward(hrom,from_roman,a,b)
        self.assertEqual(hns_read(hrom,h)[2],0);self.assertEqual(fr_read(from_roman,f)[3],1)
        self.assertEqual(fr_read(from_roman,f)[2],who)
        back_h,back_f=stage_return(hrom,from_roman,h,f,who)
        self.assertEqual(hns_read(hrom,back_h)[2],1);self.assertEqual(fr_read(from_roman,back_f)[3],0)
        gen,slots,*_=fr_read(from_roman,b)
        bad=bytearray(b);off=slots[1];bad[off+0x34]=1
        struct.pack_into('<H',bad,off+0xff6,checksum(bad[off:off+FR_LAYOUT[1][1]]))
        with self.assertRaisesRegex(ValueError,'nonempty party'):fr_read(from_roman,bad)
        with self.assertRaisesRegex(ValueError,'Unsupported or changed fixture'):stage_forward(hrom,from_roman,a,bad)
        bad=bytearray(b);bad[slots[1]+FR_ITEMS]^=1
        with self.assertRaises(ValueError):fr_read(from_roman,bad)
        self.assertEqual(digest(a),HNS_FIXTURE);self.assertEqual(digest(b),FR_FIXTURE)
if __name__=='__main__':unittest.main()
