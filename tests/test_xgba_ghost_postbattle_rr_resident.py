"""Check privately captured native resident receipt; no ROM included."""
import os, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_ghost_foreign_battle import digest, partida, RR_LAYOUT, u16, u32

class ResidentPostbattle(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('XGBA_R69_RECEIPT'),'exact private resident witness')
    def test_native_handoff_and_save(self):
        d=Path(os.environ['XGBA_R69_RECEIPT'])
        log=(d/'log').read_text()
        for marker in ('PASS RR prewarmed native Pallet phonebox with old two cards',
                       'PASS NATIVE POST-BATTLE LIVE PARTY: Cyndaquil XP186 Lv6, held consumed; Rowlet origin XP169 projects168',
                       'PASS NATIVE POSTBATTLE TARDIS WALK-OUT no initialization/Continue after request',
                       'PASS RR postbattle source suspended and native two cards exact'):
            self.assertIn(marker,log)
        self.assertNotIn('TARDIS:',log)
        for name in ('arrived','party','summary','stats','moves','saved'):
            self.assertTrue((d/f'{name}.ppm').read_bytes().startswith(b'P6\n'))
        raw=(d/'rr-normal-postbattle.sav').read_bytes()
        self.assertEqual(digest(raw),'0e121971745166a0460625eb88cd748ea2dddf39c2edd0e2e90a013072261237')
        gen, rows=partida(raw,RR_LAYOUT)
        self.assertEqual(gen,4)
        self.assertEqual([u16(q,32) for q in rows],[155,252])
        self.assertEqual([u32(q,36) for q in rows],[186,168])
        self.assertEqual(u16(rows[0],34),0)
    @unittest.skipUnless(os.environ.get('XGBA_R69_COLD') and os.environ.get('XGBA_R69_RECEIPT'),'exact private cold witness')
    def test_native_cold_both_aliases(self):
        d=Path(os.environ['XGBA_R69_COLD'])
        self.assertIn('PASS FLASH UNCHANGED',(d/'log').read_text())
        _, rows=partida((Path(os.environ['XGBA_R69_RECEIPT'])/'rr-normal-postbattle.sav').read_bytes(),RR_LAYOUT)
        b=(d/'native.bin').read_bytes()
        expected=b''.join(rows)
        self.assertEqual(b[0x24284:0x24284+200],expected)
        self.assertEqual(b[0x2552c+0x38:0x2552c+0x38+200],expected)

if __name__=='__main__':unittest.main()
