"""Destination framing tests assert visible native LCD pixels, not a mockup."""
import os,struct,unittest
from pathlib import Path
from xgba_rr_rowlet_framing import *
from xgba_battle_sprite_framing import translate_bottom

class ReviewGate(unittest.TestCase):
    def test_wrong_candidate_refused(self):
        with self.assertRaises(ValueError):frame(b'',b'')

@unittest.skipUnless(os.getenv('XGBA_R88_MATCHUP_INPUTS'),'private native LCD and exact owner inputs required')
class NativeReview(unittest.TestCase):
    def setUp(self):
        self.d=Path(os.environ['XGBA_R88_MATCHUP_INPUTS'])
        self.before=(self.d/'rr-caroot-gold.gba').read_bytes()
        self.after=(self.d/'rr-caroot-gold-framed.gba').read_bytes()
        self.ghost=(self.d/'ghost.gba').read_bytes()
    def test_exact_no_other_data_changes(self):
        from xgba_foreign_rr_battle_diagnostic import literal_lz
        self.assertEqual(frame(self.before,self.ghost),self.after)
        oldptr=u32(self.before,BACK_TABLE+8*SLOT)
        at=oldptr-0x08000000
        original=lz_page(self.before,oldptr,2048)
        size=len(literal_lz(original))
        self.assertEqual(self.before[:at],self.after[:at])
        self.assertEqual(self.before[at+size:],self.after[at+size:])
        self.assertEqual(lz_page(self.after,oldptr,2048),translate_bottom(original,61))
        self.assertEqual(bounds(pixels(lz_page(self.after,oldptr,2048))),(10,16,59,61))
    def visible(self,rom,slot,table,origin,screenshot):
        from PIL import Image
        at=u32(rom,table+8*slot)
        image=pixels(lz_page(rom,at,2048))
        pal=lz_page(rom,u32(rom,0x1811208+slot*8),32)
        rgb=[((x&31)*255//31,((x>>5)&31)*255//31,((x>>10)&31)*255//31) for x in struct.unpack('<16H',pal)]
        native=Image.open(self.d/(screenshot+'.png')).convert('RGB')
        points=[(origin[0]+x,origin[1]+y,rgb[v]) for y,row in enumerate(image) for x,v in enumerate(row) if v]
        # Native core colour conversion may differ by one 5-bit/6-bit unit.
        shown=[(x,y,c) for x,y,c in points if y<112]
        matches=sum(sum(abs(a-b) for a,b in zip(native.getpixel((x,y)),c))<=8 for x,y,c in shown)
        return len(points),matches,max(y for x,y,c in points)
    def test_native_geometry(self):
        stock=(self.d/'rr.gba').read_bytes()
        self.assertEqual(self.visible(self.before,252,BACK_TABLE,(40,49),'gold-both'),(1680,1632,112))
        self.assertEqual(self.visible(self.after,252,BACK_TABLE,(40,49),'framed-both'),(1680,1680,110))
        self.assertEqual(self.visible(stock,155,BACK_TABLE,(40,52),'stock-both'),(2062,2036,112))
        self.assertEqual(self.visible(self.after,254,0x17fa1c4,(144,14),'framed-both'),(951,951,71))
        self.assertEqual(self.visible(stock,7,0x17fa1c4,(144,20),'stock-both'),(858,858,71))
    def test_native_battle_unchanged(self):
        for phase in ('both','turn'):
            a=(self.d/('ram-'+phase+'.ewram')).read_bytes()
            b=(self.d/('framed-'+phase+'.ewram')).read_bytes()
            for address,length in ((0x23be4,176),(0x24284,100),(0x2402c,100)):
                self.assertEqual(a[address:address+length],b[address:address+length])
        self.assertEqual((self.d/'rr-caroot.sav').read_bytes(),(self.d/'fr-r88-framed.sav').read_bytes())
