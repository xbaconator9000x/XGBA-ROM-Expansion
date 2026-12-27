"""Optional owner-only acceptance. No private save or ROM shipped."""
import os
import unittest
from pathlib import Path
from zipfile import ZipFile
from xgba_tardis_opening_three import *
from xgba_hns_kanto_squirtle import *

class RegistryTest(unittest.TestCase):
    def test_explicit_starter_registry(self):
        self.assertEqual(set(KANTO_BINDINGS),{1,7})
        self.assertEqual(KANTO_BINDINGS[7].key,'squirtle')
        self.assertNotIn(4,KANTO_BINDINGS) # unsupported data is not guessed

@unittest.skipUnless(os.getenv('XGBA_R84_RECEIPT_ZIP') and os.getenv('XGBA_R83_HNS_ROM'),
                     'private exact owner native fixtures not supplied')
class JohtoNativeReceiptTest(unittest.TestCase):
    def test_actual_ghost_victory_to_johto(self):
        with ZipFile(os.environ['XGBA_R84_RECEIPT_ZIP']) as z:
            h=z.read('journey/johto-native.sav')
            f=z.read('journey/squirtle-box-native.sav')
            arr=z.read('journey/squirtle-ghost-arrival.sav')
            gg=z.read('journey/ghost-squirtle-victory-native.sav')
        self.assertTrue(verify_native_registry(Path(os.environ['XGBA_R83_HNS_ROM']).read_bytes()))
        _,_,who,party=snapshot(f,FR_LAYOUT,0x38)
        old=party[0]
        g0,_,_,arrival=snapshot(arr,FR_LAYOUT,0x38)
        g1,_,_,actual=snapshot(gg,FR_LAYOUT,0x38)
        self.assertEqual(unpack_record(old)[2]['E'],unpack_record(arrival[0])[2]['E'])
        # R84 observed native Ghost Grey reset during play, not projection.
        self.assertNotEqual(unpack_record(old)[2]['E'],unpack_record(actual[0])[2]['E'])
        doc=dict(schema='xgba-opening-three-v1',active=GG,generation=3,
                 prior=dict(dormant=dict(hns=digest(h))),squirtle=old.hex(),gg_expected_generation=g0)
        projected,ledger=stage(doc,GG,HNS,3,gg,h)
        self.assertEqual(ledger['generation'],4)
        self.assertEqual(digest(projected),'f59122b5a95af4e19e23dced3b8d2222e609774fbf26cb1d9addcb01c983f216')
        _,_,_,cards=snapshot(projected,EXPECTED_TABLE,HNS_PARTY)
        self.assertEqual(len(cards),2)
        canonical=bytes.fromhex(ledger['squirtle'])
        self.assertEqual(cards[0][80:],actual[0][80:])
        self.assertEqual(hns_restore_squirtle(canonical,cards[0],who),canonical)
        self.assertEqual(unpack_record(canonical)[2]['E'],unpack_record(old)[2]['E'])
        self.assertEqual(ledger['ghost_ev_receipt']['origin'],[0,0,0,2,1,0])
        self.assertEqual(ledger['ghost_ev_receipt']['observed'],[0]*6)
        self.assertEqual(ledger['ghost_ev_receipt']['canonical'],[0,0,0,2,1,0])
        self.assertEqual(unpack_record(cards[0])[2]['E'],unpack_record(old)[2]['E'])
        self.assertEqual(u32(unpack_record(canonical)[2]['G'],4),318)
        with self.assertRaises(ValueError):
            stage({**doc,'bulbasaur':old.hex()},GG,HNS,3,gg,h)
        with self.assertRaises(ValueError):
            stage({**doc,'squirtle':None,'prior':{'dormant':{'hns':'bad'}}},GG,HNS,3,gg,h)
