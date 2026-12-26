"""Five native campaign topology, exact owner-private replay and custody tests."""
import os,copy,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_mixed_ee import *
FIX=Path(os.environ.get('XGBA_MIXED_EE_FIXTURES','/not-provided'))
RECEIPT=Path(os.environ.get('XGBA_MIXED_EE_RECEIPT','/not-provided'))
BOOT=os.environ.get('XGBA_MIXED_EE_GG_BOOT')
class MixedEE(unittest.TestCase):
    def test_wrong_boot_refused(self):
        with self.assertRaises(ValueError):prepare_ee(bytes(131072),bytes(131072))
    @unittest.skipUnless(FIX.exists() and BOOT,'exact private bootstrap')
    def test_five_contexts(self):
        g=Path(BOOT).read_bytes();r=(FIX/'R65/normal-town.sav').read_bytes()
        later=(FIX/'R68/r68-play2/rival-actual.sav').read_bytes()
        f,h,e,doc=initialize_ee(g,r,*( (FIX/n).read_bytes() for n in ('fr-first.private.sav','hns-new-bark.seed.sav','ee-first.private.sav')),later,1)
        rr,d2=ee_stage(doc,GG,RR,1,later,r)
        fr,d3=ee_stage(d2,RR,FR,2,rr,f)
        hs,d4=ee_stage(d3,FR,HNS,3,fr,h)
        ee,d5=ee_stage(d4,HNS,EE,4,hs,e)
        self.assertEqual(d5['pair'],d3['pair'])
        self.assertEqual(d5['custody']['record_sha256'],d3['custody']['record_sha256'])
        self.assertEqual(ee_records(ee)[1][0],ee_card(partida(rr,RR_LAYOUT)[1][0]))
        for args in ((EE,FR,5,ee,fr),(EE,RR,4,ee,rr),(EE,RR,5,ee,rr[:-1])):
            with self.assertRaises(ValueError):ee_stage(d5,*args)
        bad=copy.deepcopy(d5);bad['custody']['record_sha256']='0'*64
        with self.assertRaises(ValueError):ee_stage(bad,EE,RR,5,ee,rr)
        ret,d6=ee_stage(d5,EE,RR,5,ee,rr)
        self.assertEqual(ret,rr);self.assertIsNone(d6['custody'])
        self.assertEqual(d6['pair']['entries'],d2['pair']['entries'])
        target,d7=ee_stage(d6,RR,GG,6,ret,later)
        self.assertEqual(target,later)
    @unittest.skipUnless(RECEIPT.exists(),'actual native five world receipt')
    def test_actual_native(self):
        log=(RECEIPT/'log').read_text()
        for text in ('TRANSFER ghost-grey radical-red generation=1','TRANSFER radical-red firered generation=2','TRANSFER firered heart-soul generation=3','TRANSFER heart-soul emerald generation=4','TRANSFER emerald radical-red generation=5','RESIDENT MIXED EE PREWARM'):
            self.assertIn(text,log)
        self.assertNotIn('REFUSED',log);self.assertNotIn('TARDIS:',log)
        ee=(RECEIPT/'ee-arrival.sav').read_bytes()
        self.assertEqual(ee_records(ee)[1][0],ee_card(partida((RECEIPT/'rr-native.sav').read_bytes(),RR_LAYOUT)[1][0]))
        self.assertEqual(digest(ee),'85ab34d7601bf7ecebcf1ac578b1b1becb61b013de4150a44ff67f4ad013a642')
        self.assertEqual(log.count('RESIDENT WARP native walk-out complete'),5)
        native=(RECEIPT/'ee-native.sav').read_bytes()
        self.assertEqual(ee_records(native),(2,ee_records(ee)[1]))
        self.assertEqual(digest(native),'c5403509e79201602a99bd9e8ddaf7de307a7dce750a5763dc8105917f926200')
        self.assertEqual((RECEIPT/'rr-return.sav').read_bytes(),(RECEIPT/'rr-native.sav').read_bytes())
if __name__=='__main__':unittest.main()
