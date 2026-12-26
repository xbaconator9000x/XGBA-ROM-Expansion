"""The actual uninterrupted shared native inventory replay, private fixtures."""
import os,unittest
from pathlib import Path
from xgba_tardis_pair_bag_live import *
ROOT=Path(os.environ.get('XGBA_PAIR_BAG_RESIDENT_RECEIPT','/not-provided'))
GD=os.environ.get('XGBA_GHOST_GREY_DONOR')
RD=os.environ.get('XGBA_RADICAL_RED_DONOR')
class PairBagResident(unittest.TestCase):
    def test_portal_gate(self):
        portal_coords(GG,(25,13,3,0),(25,14,3,0))
        for pos in ((20,14,3,0),(21,14,3,0)):portal_coords(RR,(20,13,3,0),pos)
        for w,n,s in ((GG,(25,13,3,0),(26,14,3,0)),
                       (GG,(25,13,3,0),(6,8,4,3)),
                       (GG,(25,14,3,0),(25,14,3,0)),
                       (RR,(20,13,4,0),(20,14,3,0)),
                       (RR,(20,13,3,0),(20,15,3,0))):
            with self.assertRaises(ValueError):portal_coords(w,n,s)
    @unittest.skipUnless(ROOT.exists() and GD and RD,'actual private native receipt and exact original donors')
    def test_native_shared_roundtrip(self):
        log=(ROOT/'log').read_text()
        for text in ('TRANSFER ghost-grey radical-red generation=1','TRANSFER radical-red ghost-grey generation=2','TRANSFER ghost-grey radical-red generation=3',
                     "escrow=(('item:POTION', 'single-use', 1),)", "shared=(('item:POKE_BALL', 'single-use', 8), ('item:POTION', 'single-use', 1)) escrow=()"):
            self.assertIn(text,log)
        self.assertEqual(log.count('RESIDENT WARP native walk-out complete'),3)
        self.assertEqual(log.count('verified paired party and bag aliases and Flash'),3)
        self.assertNotIn('REFUSED',log);self.assertNotIn('TARDIS:',log)
        donors={GG:Path(GD).read_bytes(),RR:Path(RD).read_bytes()}
        expected=(('gg-native',GG,4,10,0),('rr-arrival',RR,3,10,0),('rr-native3',RR,4,9,1),('gg-return',GG,4,9,0),('gg-native2',GG,5,8,0),('rr-return',RR,4,8,1))
        previous={}
        for name,w,gen,balls,potion in expected:
            raw=(ROOT/(name+'.sav')).read_bytes()
            g,rows,order=party.records(raw,w)
            self.assertEqual(g,gen)
            self.assertEqual(len(order),2)
            self.assertEqual(order,['16c5ee1caeb583ce','e9b1efe2169d8aa7'])
            self.assertEqual(tuple(party.values(rows[k],w)['xp'] for k in order),(186,169 if w==GG else 168))
            # All party bytes remain exactly equal per native representation.
            if w in previous:self.assertEqual(rows,previous[w])
            previous[w]=rows
            shared,local=region(w).capture(donors[w],raw)
            self.assertEqual(shared,tuple([('item:POKE_BALL','single-use',balls)]+([('item:POTION','single-use',potion)] if potion else [])))
            self.assertEqual(local,())
            if w==RR:
                _,s=party.checked_sections(raw,party.LAYOUT[w])
                self.assertEqual(raw[s[1]+0x298:s[1]+0x29c],bytes.fromhex('0d000100') if name=='rr-arrival' else bytes(4))
        for name in ('rr-pc-withdraw','rr-pc-obtained','rr-pc-empty','rr-ball-tossed','gg-balls-return','gg-ball-tossed','rr-final-balls','rr-final-potion'):
            self.assertTrue((ROOT/(name+'.ppm')).read_bytes().startswith(b'P6\n'))
        self.assertEqual(digest((ROOT/'rr-return.sav').read_bytes()),'6e60aacdc47b756ba21c0d2b6a48b48cbf2302076a52618a2377721b0965fb23')

if __name__=='__main__':unittest.main()
