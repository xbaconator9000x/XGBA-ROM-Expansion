"""Source-only town fixture and native receipt tests; no private input embedded."""
import os,sys,unittest,re,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_rr_resident_town import *

class Town(unittest.TestCase):
    def test_wrong_town_seed_refused(self):
        with self.assertRaises(ValueError): place(bytes(131072),b'',b'')
    @unittest.skipUnless(os.environ.get('XGBA_TOWN_PRIVATE'),'private exact fixtures')
    def test_native_stage_and_projection(self):
        d=Path(os.environ['XGBA_TOWN_PRIVATE'])
        raw=(d/'native-town.sav').read_bytes();rr=(d/'rr.gba').read_bytes()
        img=(d/'rr-town.gba').read_bytes();seed=place(raw,rr,img)
        self.assertEqual(digest(seed),'a742a4ada7416ada3693c4bab485fa8eba6b99600fed765aa709bccd1e1f3203')
        _,s=checked_sections(raw,RR_LAYOUT);q=s[1];changed={i for i,(a,b) in enumerate(zip(raw,seed)) if a!=b}
        self.assertTrue(changed and changed <= set(range(q+0x8e0+120,q+0x8e0+144))|{q+0xff6,q+0xff7})
        out=(d/'rr-town-projected.sav').read_bytes();self.assertEqual(digest(out),'676743de0ad23440b1d546fb049cfc5e483e33c2f12e12bbd4e7cabcfe4a4baf')
        self.assertEqual(u32(out,q+0x34),2);self.assertEqual(out[q+0x9c:q+0x100],seed[q+0x38:q+0x9c]);self.assertEqual(struct.unpack_from('<II',out,q+0x38),(3807359465,2810879254))
    @unittest.skipUnless(os.environ.get('XGBA_TOWN_RECEIPT'),'private native receipt')
    def test_native_visible_warp_and_walkout(self):
        d=Path(os.environ['XGBA_TOWN_RECEIPT']);log=(d/'log').read_text()
        for text in ('PASS RR native resident prewarmed inside destination phonebox','PASS AUTHENTICATED LIVE FOREIGN ROWLET TRANSFER','PASS NATIVE DESTINATION WALK-OUT','PASS RESIDENT DISPLAY HANDOFF','PASS SAME-PROCESS SOURCE SUSPENDED EXACT','POS=21,14 map=3,0 party=2'):
            self.assertIn(text,log)
        events=[tuple(map(int,m)) for m in re.findall(r'OAM=(\d+) hidden=(\d+) frame=(\d+) scene shade=(\d+)',log)]
        self.assertTrue(any(h==1 and e<246 and shade==16 for _,h,e,shade in events))
        self.assertTrue(any(h==1 and e>369 and shade==16 for _,h,e,shade in events))
        self.assertTrue(any(e==309 and shade==0 for _,h,e,shade in events))
        self.assertEqual(len(list((d/'frames').glob('*.ppm'))),381)

if __name__=='__main__':unittest.main()
