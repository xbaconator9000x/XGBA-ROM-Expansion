"""Native original H&S held Oran consumption counterpart; not transfer."""
import os,struct,unittest,zipfile,json
from pathlib import Path
from test_xgba_native_hns_lucky_egg import inspect,bank,digest,held,xp,medicine,CONTROL
from xgba_native_held_effects import review_hns_oran_berry,review_firered_oran_berry,HNS_CART
from xgba_shared_item_catalogue import extract,HNS_ID
from xgba_shared_dex_extract import packed
BUNDLE=os.getenv('XGBA_R164_NATIVE_BUNDLE');PROOF=os.getenv('XGBA_R170_NATIVE_PROOF')
FIXTURE='bcb03556c41d28daa7146a70362a8f91e29493a32517650809f119e76bd1c165'
SAVED='75783f556f9c567bb170fcfc77a2e6f04f3b12ae3c075d9e452ca623ebc8fee2'
class NativeHnsOran(unittest.TestCase):
    def test_bad_donor(self):
        with self.assertRaises(ValueError):review_hns_oran_berry(b'bad')
    @unittest.skipUnless(BUNDLE,'optional exact owner donors')
    def test_native_counterpart_only(self):
        with zipfile.ZipFile(BUNDLE) as z:rom=z.read('campaigns/heart-soul.gba');fr=z.read('campaigns/firered.gba')
        self.assertEqual(digest(rom),HNS_CART)
        pages,audit=extract(rom,HNS_ID,packed)
        self.assertEqual(audit['reviewed_held_identities'],5)
        berry=json.loads(pages[HNS_ID+'.item.0208.definition.json'])
        self.assertEqual(berry['reviewed_held_identity']['key'],'held:ORAN_BERRY')
        self.assertEqual(berry['existing_bag_rule']['semantic'],'item:ORAN_BERRY')
        self.assertEqual(berry['existing_bag_rule']['policy'],'single-use')
        r=berry['native_behavior_review'];f=review_firered_oran_berry(fr)
        self.assertEqual((r['hp_before'],r['hp_after'],r['hp_max'],r['hp_restored']),(10,20,20,10))
        self.assertEqual((r['native_item_id'],f['native_item_id']),(520,139))
        self.assertNotEqual(r['record_sha256'],f['record_sha256'])
        for item in (r,f):
            self.assertFalse(item['held_item_retained'])
            self.assertEqual((item['destination_behavior'],item['transfer_policy']),('native-unmapped','origin-local'))
    @unittest.skipUnless(PROOF,'optional owner-native receipts')
    def test_native_consumed_save_and_cold(self):
        p=Path(PROOF);raw,seed,saved,cold=((p/n).read_bytes() for n in ('control-fixture.sav','oran-fixture.sav','oran-saved.sav','oran-cold.sav'))
        self.assertEqual(tuple(map(digest,(raw,seed,saved,cold))),(CONTROL,FIXTURE,SAVED,SAVED))
        self.assertEqual(saved,cold)
        a,b,c=map(inspect,(raw,seed,saved))
        self.assertEqual((a[0],b[0],c[0]),(5,5,6))
        self.assertEqual(tuple(map(held,(a,b,c))),(0,520,0))
        self.assertEqual(tuple(map(xp,(a,b,c))),(149,149,163))
        self.assertEqual(a[2][:28],b[2][:28]);self.assertEqual(b[2][:28],c[2][:28])
        self.assertEqual(a[2][80:],b[2][80:]);self.assertEqual(a[3]['M'],b[3]['M']);self.assertEqual(b[3]['M'],c[3]['M'])
        self.assertEqual(a[3]['E'],b[3]['E']);self.assertEqual(c[3]['E'],b'\x01\x00\x00\x01'+bytes(8))
        self.assertEqual(a[3]['A'],b[3]['A']);self.assertEqual(c[3]['A'],bytes.fromhex('21002b00000000001e140000'))
        self.assertEqual(c[2][86],19);self.assertEqual(c[3]['G'][9],70)
        self.assertEqual(tuple(map(medicine,(raw,seed,saved))),(((28,1),),)*3)
        self.assertEqual(a[4:],b[4:]);self.assertEqual(b[4],c[4])
        _,s=bank(raw);k=s[1];start=k+0x23c
        allow={start+28,start+29,start+34,start+35,k+0xff6,k+0xff7}
        self.assertTrue(all(x==y or i in allow for i,(x,y) in enumerate(zip(raw,seed))))
