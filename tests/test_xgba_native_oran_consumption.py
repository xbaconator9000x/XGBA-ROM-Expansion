"""Actual native held Oran consumption remains distinct from bag rules."""
import os,struct,unittest,zipfile,json
from pathlib import Path
from test_xgba_native_lucky_egg import inspect,digest,held,items_and_money,CONTROL_SEED
from xgba_native_held_effects import review_firered_oran_berry,FR_CART
from xgba_shared_item_catalogue import extract,FR_ID
from xgba_shared_dex_extract import packed
BUNDLE=os.getenv('XGBA_R164_NATIVE_BUNDLE');PROOF=os.getenv('XGBA_R169_NATIVE_PROOF')
FIXTURE='4d55f059241783e78aaa5db82da436611c5004f256ee38f5e9232f0f7d8f960b'
SAVED='751237228e94160bddf836205cea50eaedc37e3ee930d18c000b6478f30991c2'
class OranNative(unittest.TestCase):
    def test_bad_donor(self):
        with self.assertRaises(ValueError):review_firered_oran_berry(b'bad')
    @unittest.skipUnless(BUNDLE,'optional exact owner donor')
    def test_native_only_held_policy(self):
        with zipfile.ZipFile(BUNDLE) as z:rom=z.read('campaigns/firered.gba')
        self.assertEqual(digest(rom),FR_CART)
        pages,audit=extract(rom,FR_ID,packed)
        self.assertEqual(audit['reviewed_held_identities'],5)
        berry=json.loads(pages[FR_ID+'.item.008b.definition.json'])
        self.assertEqual(berry['reviewed_held_identity']['key'],'held:ORAN_BERRY')
        # Do not confuse existing shared consumable bag rule with held portability.
        self.assertEqual(berry['existing_bag_rule']['semantic'],'item:ORAN_BERRY')
        self.assertEqual(berry['existing_bag_rule']['policy'],'single-use')
        r=berry['native_behavior_review']
        self.assertEqual((r['hp_before'],r['hp_after'],r['hp_max'],r['hp_restored']),(10,20,21,10))
        self.assertFalse(r['held_item_retained'])
        self.assertEqual((r['destination_behavior'],r['transfer_policy']),('native-unmapped','origin-local'))
    @unittest.skipUnless(PROOF,'optional exact owner native receipts')
    def test_native_consumed_save_and_cold(self):
        p=Path(PROOF)
        raw,seed,saved,cold=( (p/n).read_bytes() for n in ('control-fixture.sav','oran-fixture.sav','oran-saved.sav','oran-cold.sav'))
        self.assertEqual(tuple(map(digest,(raw,seed,saved,cold))),(CONTROL_SEED,FIXTURE,SAVED,SAVED))
        self.assertEqual(saved,cold)
        a,b,c=map(inspect,(raw,seed,saved))
        self.assertEqual((a[0],b[0],c[0]),(1,1,2))
        self.assertEqual(tuple(map(held,(a,b,c))),(0,139,0))
        self.assertEqual(a[4][:28],b[4][:28]);self.assertEqual(b[4][:28],c[4][:28])
        self.assertEqual(a[4][80:],b[4][80:]);self.assertEqual(a[5]['A'],b[5]['A'])
        self.assertEqual(a[5]['M'],b[5]['M']);self.assertEqual(b[5]['M'],c[5]['M'])
        self.assertEqual(a[5]['E'],b[5]['E']);self.assertEqual(b[5]['E'],c[5]['E'])
        self.assertEqual(a[6:],b[6:]);self.assertEqual(b[6],c[6])
        self.assertEqual(tuple(items_and_money(v,x) for v,x in ((raw,a),(seed,b),(saved,c))),((((13,3),),3000),)*3)
        off=b[1][1]; allowed=set(range(off+0x38+28,off+0x38+80))|{off+0xff6,off+0xff7}
        self.assertTrue(all(x==y or i in allowed for i,(x,y) in enumerate(zip(raw,seed))))
        g=bytearray(a[5]['G']);g[2:4]=b'\x8b\0';self.assertEqual(b[5]['G'],g)
