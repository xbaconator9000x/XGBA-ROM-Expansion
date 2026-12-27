import os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_pc_odyssey import *
from xgba_tardis_mixed_od import RR_LAYOUT

class OdysseyPC(unittest.TestCase):
    def test_exact_profile(self):
        p=profile()
        self.assertEqual((p.world,p.width,p.slots,p.storage_size),(OD,80,420,33744))
        self.assertEqual((p.count_offset,p.party_offset,p.count_width),(0x34,0x38,4))
        with self.assertRaisesRegex(ValueError,'exact reviewed Odyssey'):
            read(p,bytes(32<<20),bytes(0x20000))

    @unittest.skipUnless(os.environ.get('XGBA_OD_PC_INPUTS'),'private donor/receipt required')
    def test_exact_r79_cyndaquil_binding(self):
        p=Path(os.environ['XGBA_OD_PC_INPUTS'])
        rom=(p/'od.gba').read_bytes();save=(p/'od-native.sav').read_bytes()
        a=read(profile(),rom,save)
        rr=(p/'rr-native.sav').read_bytes();_,sec=checked_sections(rr,RR_LAYOUT)
        canonical=rr[sec[1]+0x38:sec[1]+0x9c]
        b=rr_cyndaquil(canonical,a.party[2])
        self.assertEqual(len(a.party),3)
        self.assertEqual(b.revision(0).view(OD).boxed,a.party[2][:80])
        self.assertEqual(digest(a.party[2][:80]),'bcc293cbb0c34099cee97db427f3f5c69ad5b01dd4a5ab344ed649e83d3e7ffa')
        self.assertEqual(b.revision(0).view(RR).boxed,canonical[:80])
        with self.assertRaisesRegex(ValueError,'projection'):
            rr_cyndaquil(canonical,a.party[0])

    @unittest.skipUnless(os.environ.get('XGBA_OD_PC_RECEIPTS') and os.environ.get('XGBA_OD_PC_INPUTS'),'private native PC receipts required')
    def test_native_local_cycle(self):
        p=Path(os.environ['XGBA_OD_PC_INPUTS']);r=Path(os.environ['XGBA_OD_PC_RECEIPTS'])
        rom=(p/'od.gba').read_bytes()
        rr=(p/'rr-native.sav').read_bytes();_,sec=checked_sections(rr,RR_LAYOUT)
        canonical=rr[sec[1]+0x38:sec[1]+0x9c]
        a,b,c,d=((r/n).read_bytes() for n in ('int/save0006.sav','int/save0012.sav','intcold/save0005.sav','intfinal2/save0002.sav'))
        self.assertEqual(verify_cycle(rom,(p/'od-native.sav').read_bytes(),a,b,c,d,canonical)['generations'],(2,3,4,5))
