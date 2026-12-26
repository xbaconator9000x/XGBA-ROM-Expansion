"""Exact owner-private R65 reverse custody preflight, no ROM fixture bundled."""
import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_rr_resident_return import *

class ReverseCustody(unittest.TestCase):
    def test_invalid_input_refuses(self):
        with self.assertRaises(ValueError):preflight(b'',b'',b'',b'',b'')
    @unittest.skipUnless(os.environ.get('XGBA_R66_PRIVATE'),'requires exact private owner fixtures')
    def test_native_receipt_and_rejection(self):
        d=Path(os.environ['XGBA_R66_PRIVATE'])
        inputs=[(d/n).read_bytes() for n in ('ghost.gba','rr.gba','rowlet-native.sav','repro.sav','normal-town.sav')]
        before=tuple(map(digest,inputs))
        report=preflight(*inputs)
        self.assertFalse(report['arm_allowed'])
        self.assertEqual(report['route'],3)
        g, rr=report['entries']
        self.assertEqual((g['canonical_id'],rr['canonical_id']),('ghost-grey.1.0.5.species.0001','radical-red.4.1.species.009b'))
        native=partida(inputs[2],FR_LAYOUT)[1][0]
        foreign=partida(inputs[-1],RR_LAYOUT)[1][1]
        self.assertEqual(bytes.fromhex(g['record']),native)
        self.assertEqual(bytes.fromhex(rr['record']),foreign)
        self.assertEqual(u16(foreign,34),139)
        self.assertEqual(tuple(struct.unpack_from('<4H',foreign,44)),(33,43,0,0))
        self.assertEqual(u32(foreign,0),rr['pid'])
        self.assertEqual(u32(foreign,4),rr['ot'])
        self.assertEqual(tuple(map(digest,inputs)),before)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'custody.json'
            write_receipt(report,p)
            self.assertEqual(json.loads(p.read_bytes()),report)
            with self.assertRaises(FileExistsError):write_receipt(report,p)
        # Each torn/mutated witness fails before any route is armed or file changes.
        for idx in range(len(inputs)):
            bad=list(inputs)
            changed=bytearray(bad[idx]);changed[-1]^=1;bad[idx]=bytes(changed)
            with self.subTest(idx=idx),self.assertRaises(ValueError):
                preflight(*bad)

    @unittest.skipUnless(os.environ.get('XGBA_R66_PRIVATE') and os.environ.get('XGBA_R66_NATIVE'),'actual private reverse transfer receipts')
    def test_actual_native_return(self):
        d=Path(os.environ['XGBA_R66_PRIVATE']);n=Path(os.environ['XGBA_R66_NATIVE'])
        reference=(d/'normal-town.sav').read_bytes()
        self.assertEqual((n/'retained-rr.sav').read_bytes(),reference)
        self.assertEqual((n/'normal-town.sav').read_bytes(),reference)
        log=(n/'log').read_text()
        self.assertIn('PASS NATIVE REVERSE WALK-OUT: no initialization or Continue after reverse request',log)
        self.assertEqual(log.count('PASS LIMITED NATIVE RETURN: exact Rowlet restored'),2)
        self.assertIn('LIMITED PRIVATE ESCROW',log)
        self.assertIn('POS=25,14 map=3,0 party=1',log)
        for shot in ('return-menu.ppm','return-selected.ppm','returned.ppm','returned-party.ppm'):
            self.assertTrue((n/shot).read_bytes().startswith(b'P6\n240 160\n255\n'))

if __name__=='__main__':unittest.main()
