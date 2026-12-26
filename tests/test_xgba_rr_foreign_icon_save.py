"""Private exact donor and native normal Save/cold readback tests."""
import os,sys,unittest,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_rr_resident_town import *
from xgba_rr_foreign_icon import *

class IconSave(unittest.TestCase):
    def test_wrong_donors_refuse(self):
        with self.assertRaises(ValueError):extract_icon(bytes(32))
        with self.assertRaises(ValueError):bind_icon(bytes(32),Path('not-read'))
    @unittest.skipUnless(os.environ.get('XGBA_ICON_PRIVATE'),'exact private source and target')
    def test_native_icon_binding(self):
        d=Path(os.environ['XGBA_ICON_PRIVATE']);g=(d/'ghost.gba').read_bytes();old=(d/'rr-town.gba').read_bytes();m=Path(os.environ['XGBA_ICON_CATALOG'])/'manifest.json'
        src=extract_icon(g);new=bind_icon(old,m)
        self.assertEqual(digest(new),'26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140')
        allowed=set(range(ICON_FREE,ICON_FREE+1024))|set(range(0x17fe6cc+252*4,0x17fe6cc+253*4))
        self.assertTrue(all(x==y or i in allowed for i,(x,y) in enumerate(zip(old,new))))
        tiles=src[PREFIX+'icon.tiles'];mapping={0:0,2:2,3:3,4:15}
        self.assertEqual(new[ICON_FREE:ICON_FREE+1024],bytes(mapping[b&15]|mapping[b>>4]<<4 for b in tiles))
        self.assertEqual(old[0x3d3740:0x3d37a0],new[0x3d3740:0x3d37a0])
    @unittest.skipUnless(os.environ.get('XGBA_ICON_PRIVATE') and os.environ.get('XGBA_ICON_NATIVE') and os.environ.get('XGBA_ICON_COLD'),'native private receipts')
    def test_actual_native_save_and_cold(self):
        d=Path(os.environ['XGBA_ICON_PRIVATE']);n=Path(os.environ['XGBA_ICON_NATIVE']);c=Path(os.environ['XGBA_ICON_COLD']);raw=(n/'normal-town.sav').read_bytes();old=(d/'rr-town-projected.sav').read_bytes()
        g,s=checked_sections(raw,RR_LAYOUT);pg,ps=checked_sections(old,RR_LAYOUT);p=s[1];q=ps[1]
        self.assertEqual((pg,g),(2,3));self.assertEqual(raw[p:p+6],bytes.fromhex('15000e000300'))
        self.assertEqual(raw[p+0x38:p+0x100],old[q+0x38:q+0x100]);self.assertEqual(digest(raw),'2a9f9abb2f1aa07425ce8aad43fdd0b514c0de21b6e355b97618f5c0bfe1f9ec')
        mem=(c/'native.bin').read_bytes();self.assertEqual(mem[0x24029],2)
        self.assertEqual(mem[0x24284:0x2434c],raw[p+0x38:p+0x100])
        self.assertIn('PASS FLASH UNCHANGED',(c/'log').read_text())
        self.assertIn('native destination ordinary Save exact party',(n/'log').read_text())
        self.assertEqual((n/'party.ppm').read_bytes(),(c/'party.ppm').read_bytes())

if __name__=='__main__':unittest.main()
