"""Private exact R71 Quilava evolved origin return and native receipt."""
import os, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_rr_foreign_evolved_return import *

PROJECTED='40d8644b427681789153244e09717b60db294c0005a9c381b0925dd521ab9ff6'
NATIVE='8f1e89ed75e39b638dae2e9d55391e38c62ee2a76a359d4009e1c771f5501b04'
class EvolvedReturn(unittest.TestCase):
    def test_bad_input_refuses(self):
        with self.assertRaises(ValueError):project_evolved(b'',b'',b'',b'')

    @unittest.skipUnless(all(os.environ.get(k) for k in ('XGBA_R73_INPUT','XGBA_R73_RR_PRIOR','XGBA_R73_GHOST_NORMAL')),'exact owner private inputs')
    def test_exact_projection(self):
        p=Path(os.environ['XGBA_R73_INPUT'])
        old=Path(os.environ['XGBA_R73_RR_PRIOR']).read_bytes()
        evolved=Path(os.environ['XGBA_R73_GHOST_NORMAL']).read_bytes()
        a=project_evolved(old,evolved,(p/'ghost.gba').read_bytes(),(p/'rr.gba').read_bytes())
        self.assertEqual(digest(a),PROJECTED)
        _,r=partida(old,RR_LAYOUT);gen,q=partida(a,RR_LAYOUT)
        self.assertEqual(gen,4);self.assertEqual(q[1],r[1])
        self.assertEqual(q[0][:32],r[0][:32]);self.assertEqual(q[0][68:80],r[0][68:80])
        self.assertEqual(q[0][44:56],r[0][44:56]);self.assertEqual(q[0][56:68],r[0][56:68])
        self.assertEqual((u16(q[0],32),u16(q[0],34),u32(q[0],36),q[0][41],q[0][84],u16(q[0],86),u16(q[0],88)),(156,0,2535,59,16,48,48))
        _,s=checked_sections(old,RR_LAYOUT);off=s[1]
        self.assertTrue(all(off+0x38<=i<off+0x9c or off+0xff6<=i<off+0xff8 for i,(x,y) in enumerate(zip(old,a)) if x!=y))

    @unittest.skipUnless(os.environ.get('XGBA_R73_RECEIPT'),'exact private native receipt')
    def test_native_resident_and_normal_save(self):
        p=Path(os.environ['XGBA_R73_RECEIPT']);log=(p/'log').read_text()
        for m in ('PASS RR prewarmed native Pallet phonebox with old two cards',
                  'PASS NATIVE EVOLVED LIVE PARTY: Quilava native156 XP2535 Lv16, no held item; Rowlet origin XP169 projects168',
                  'PASS NATIVE EVOLVED TARDIS WALK-OUT no initialization/Continue after request',
                  'PASS RR evolved source suspended and native two cards exact',
                  'RR ordinary evolved inverse Save SHA256='+NATIVE):self.assertIn(m,log)
        self.assertNotIn('TARDIS:',log)
        s=(p/'rr-normal-evolved.sav').read_bytes();self.assertEqual(digest(s),NATIVE)
        gen,rows=partida(s,RR_LAYOUT);self.assertEqual(gen,5)
        self.assertEqual([u16(q,32) for q in rows],[156,252]);self.assertEqual([u32(q,36) for q in rows],[2535,168])
        self.assertEqual((rows[0][41],rows[0][84],u16(rows[0],34)),(59,16,0))
        if os.environ.get('XGBA_R73_RR_PRIOR'):
            _,old=partida(Path(os.environ['XGBA_R73_RR_PRIOR']).read_bytes(),RR_LAYOUT)
            self.assertEqual(rows[1],old[1])
            self.assertEqual(rows[0][:32],old[0][:32]);self.assertEqual(rows[0][68:80],old[0][68:80])
        for name in ('arrived','party','summary','stats','moves','saved'):
            self.assertTrue((p/f'{name}.ppm').read_bytes().startswith(b'P6\n'))

    @unittest.skipUnless(os.environ.get('XGBA_R73_COLD') and os.environ.get('XGBA_R73_RECEIPT'),'exact private cold witness')
    def test_native_cold(self):
        p=Path(os.environ['XGBA_R73_RECEIPT']);c=Path(os.environ['XGBA_R73_COLD'])
        _,rows=partida((p/'rr-normal-evolved.sav').read_bytes(),RR_LAYOUT)
        b=(c/'native.bin').read_bytes();expected=b''.join(rows)
        self.assertEqual(b[0x24284:0x24284+200],expected)
        self.assertEqual(b[0x2552c+0x38:0x2552c+0x38+200],expected)
        self.assertIn('PASS FLASH UNCHANGED',(c/'log').read_text())
        for n in ('summary','stats','moves'):self.assertEqual((p/f'{n}.ppm').read_bytes(),(c/f'{n}.ppm').read_bytes())
if __name__=='__main__':unittest.main()
