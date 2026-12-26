"""Exact native H&S supplemental route and shared-custody failure cases."""
import os,copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_mixed_hns import *
FIX=Path(os.environ.get('XGBA_PAIR_FIXTURES','/not-provided'))
F=os.environ.get('XGBA_MIXED_FR_SEED')
H=os.environ.get('XGBA_MIXED_HNS_SEED')
RECEIPT=Path(os.environ.get('XGBA_MIXED_HNS_RECEIPT','/not-provided'))
def witness(pattern):return next(FIX.glob(pattern)).read_bytes()
class MixedHNS(unittest.TestCase):
    def test_refuses_unknown_bootstrap(self):
        with self.assertRaises(ValueError):prepare_hns(bytes(131072),bytes(131072))
    @unittest.skipUnless(FIX.exists() and F and H,'exact private native bootstrap')
    def test_direct_context_hop(self):
        gg=witness('R67-foreign/*/ghost-normal.sav')
        rr=witness('R65-Private/normal-town.sav')
        later=witness('R68-native/*/rival-actual.sav')
        fr0,hns0,doc=initialize_hns(gg,rr,Path(F).read_bytes(),Path(H).read_bytes(),later,1)
        r,d2=hns_stage(doc,GG,RR,1,later,rr)
        f,d3=hns_stage(d2,RR,FR,2,r,fr0)
        h,d4=hns_stage(d3,FR,HNS,3,f,hns0)
        self.assertEqual(h,hns0)
        self.assertEqual(d4['pair'],d3['pair'])
        self.assertEqual(d4['custody']['record_sha256'],d3['custody']['record_sha256'])
        self.assertEqual(hns_records(h)[1][0],hns_card(partida(r,RR_LAYOUT)[1][0]))
        for args in ((HNS,GG,4,h,later),(HNS,RR,3,h,r),(HNS,RR,4,h,r[:-1])):
            with self.assertRaises(ValueError):hns_stage(d4,*args)
        bad=copy.deepcopy(d4);bad['custody']['record_sha256']='0'*64
        with self.assertRaises(ValueError):hns_stage(bad,HNS,RR,4,h,r)
        ret,d5=hns_stage(d4,HNS,RR,4,h,r)
        self.assertEqual(ret,r);self.assertIsNone(d5['custody'])
        self.assertEqual(d5['pair']['entries'],d2['pair']['entries'])
        ghost,d6=hns_stage(d5,RR,GG,5,ret,later)
        self.assertEqual(ghost,later);self.assertEqual(len(records(ghost,GG)[1]),2)
    @unittest.skipUnless(RECEIPT.exists(),'private native four world receipt')
    def test_actual_native(self):
        log=(RECEIPT/'log').read_text()
        for tag in ('TRANSFER ghost-grey radical-red generation=1','TRANSFER radical-red firered generation=2','TRANSFER firered heart-soul generation=3','RESIDENT MIXED HNS PREWARM','TRANSFER heart-soul radical-red generation=4'):
            self.assertIn(tag,log)
        self.assertEqual((RECEIPT/'rr-return.sav').read_bytes(),(RECEIPT/'rr-native.sav').read_bytes())
        self.assertTrue((RECEIPT/'hns-party.ppm').read_bytes().startswith(b'P6\n'))
        from xgba_tardis_professor_native import save_fields
        arrived=(RECEIPT/'hns-arrival.sav').read_bytes()
        native=(RECEIPT/'hns-native.sav').read_bytes()
        self.assertEqual(save_fields(arrived),(2,0,2,(20,12,0,0),1))
        self.assertEqual(save_fields(native),(3,1,2,(23,12,0,0),1))
        self.assertEqual(hns_records(native)[1],hns_records(arrived)[1])
        self.assertEqual(digest(native),'9fe42346210f3e65073b30455fb7ea40e2e405beeafd3c91997bed80cf4a07df')

        self.assertNotIn('REFUSED',log);self.assertNotIn('TARDIS:',log)
        self.assertEqual(hns_records((RECEIPT/'hns-arrival.sav').read_bytes())[1][0],hns_card(partida((RECEIPT/'rr-native.sav').read_bytes(),RR_LAYOUT)[1][0]))

if __name__=='__main__':unittest.main()
