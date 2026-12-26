"""Private native common-host output receipt; no protected fixtures shipped."""
import os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_pair_ledger import *
FIX=Path(os.environ.get('XGBA_PAIR_RESIDENT_RECEIPT','/not-provided'))
class PairResident(unittest.TestCase):
    @unittest.skipUnless(FIX.exists(),'exact owner-private common pilot receipt')
    def test_native_roundtrip(self):
        log=(FIX/'log').read_text()
        self.assertIn('RESIDENT PAIR PREWARM exact native RR boarded',log)
        self.assertIn('TRANSFER ghost-grey radical-red generation=1',log)
        self.assertIn('TRANSFER radical-red ghost-grey generation=2',log)
        self.assertEqual(log.count('boot/reset/input injection=0'),4)
        self.assertEqual(log.count('RESIDENT WARP native walk-out complete'),2)
        self.assertEqual(log.count('SHARED PAIR verified generation='),2)
        self.assertNotIn('REFUSED',log);self.assertNotIn('TARDIS:',log)
        self.assertIn('STATUS ghost-grey generation=3',log)
        for world in (GG,RR):
            rows=[x for x in log.splitlines() if x.startswith('DIGEST '+world+' native=')]
            # Repeated exact dormant digest including CPU/PPU and LCD across
            # destination native gameplay, and across final view.
            self.assertTrue(any(rows.count(x)>1 for x in rows))
        for n in ('arrived-final','summary','stats','saved','rr-selected','ghost-returned','ghost-party2'):
            self.assertTrue((FIX/(n+'.ppm')).read_bytes().startswith(b'P6\n'))
        ret=(FIX/'ghost-returned.sav').read_bytes()
        rr=(FIX/'rr-native.sav').read_bytes()
        projected=(FIX/'projected.sav').read_bytes()
        self.assertEqual(digest(projected),'295527ffc97a909db0a54aa9aebc2d754912d4261f921e0df3326cb45557650c')
        self.assertEqual(digest(ret),'a745928422ca7a4d78029336c48e0d0490e2d2282714f4c9bd8f0ee2f0e5dff1')
        self.assertEqual(digest(rr),'e093c7f2e7f57412114ab69db72ad1cdc34364b109db28091367a170b4c415a3')
        pg,pr,po=records(projected,RR);rg,rrr,ro=records(rr,RR);gg,gr,go=records(ret,GG)
        self.assertEqual(rg,pg+1);self.assertEqual(rrr,pr);self.assertEqual(ro,po);self.assertEqual(go,po)
        self.assertEqual([kind(gr[k],GG) for k in go],[kind(rrr[k],RR) for k in ro])
        self.assertEqual([values(gr[k],GG)['xp'] for k in go],[186,169])
        self.assertEqual([values(rrr[k],RR)['xp'] for k in ro],[186,168])
        self.assertTrue(all(not values(c,RR)['held'] for c in rrr.values()))
    @unittest.skipUnless(os.environ.get('XGBA_PAIR_RESIDENT_COLD') and FIX.exists(),'exact private fresh native Continue')
    def test_cold_normal_save(self):
        d=Path(os.environ['XGBA_PAIR_RESIDENT_COLD'])
        self.assertIn('PASS FLASH UNCHANGED',(d/'log').read_text())
        _,rr,_=records((FIX/'rr-native.sav').read_bytes(),RR)
        expected=b''.join(rr.values());ram=(d/'native.bin').read_bytes()
        self.assertEqual(ram[0x24284:0x24284+200],expected)
        self.assertEqual(ram[0x2552c+0x38:0x2552c+0x38+200],expected)
        for name in ('party','summary','stats','moves'):
            self.assertEqual((d/(name+'.ppm')).read_bytes(),(FIX/(name+'.ppm')).read_bytes())

if __name__=='__main__':unittest.main()
