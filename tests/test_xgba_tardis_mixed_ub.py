"""Exact six-context native mixed owner and fail-closed story gate."""
import os,copy,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_mixed_ub import *
FIX=Path(os.getenv('XGBA_MIXED_EE_FIXTURES','/not-provided'))
BOOT=os.getenv('XGBA_MIXED_EE_GG_BOOT')
RECEIPT=Path(os.getenv('XGBA_MIXED_UB_RECEIPT','/not-provided'))
class MixedUB(unittest.TestCase):
    def test_wrong_seed(self):
        with self.assertRaises(ValueError):prepare_ub(bytes(131072),bytes(131072))
    @unittest.skipUnless(FIX.exists() and BOOT,'exact private fixtures')
    def test_six_contexts(self):
        g=Path(BOOT).read_bytes();r=(FIX/'R65/normal-town.sav').read_bytes();later=(FIX/'R68/r68-play2/rival-actual.sav').read_bytes()
        f,h,e,u,doc=initialize_ub(g,r,*((FIX/n).read_bytes() for n in ('fr-first.private.sav','hns-new-bark.seed.sav','ee-first.private.sav','ub-first.private.sav')),later,1)
        rr,d2=ub_stage(doc,GG,RR,1,later,r);fr,d3=ub_stage(d2,RR,FR,2,rr,f)
        hs,d4=ub_stage(d3,FR,HNS,3,fr,h);ee,d5=ub_stage(d4,HNS,EE,4,hs,e)
        ub,d6=ub_stage(d5,EE,UB,5,ee,u)
        self.assertEqual(escape_checkpoint(ub),(False,(4,10,3,4),1))
        self.assertEqual(ub_records(ub)[1][0],ub_card(partida(rr,RR_LAYOUT)[1][0]))
        self.assertEqual(d6['custody']['record_sha256'],d5['custody']['record_sha256'])
        for args in ((UB,FR,6,ub,fr),(UB,RR,5,ub,rr),(UB,RR,6,ub,rr[:-1])):
            with self.assertRaises(ValueError):ub_stage(d6,*args)
        bad=copy.deepcopy(d6);bad['custody']['record_sha256']='0'*64
        with self.assertRaises(ValueError):ub_stage(bad,UB,RR,6,ub,rr)
        ret,d7=ub_stage(d6,UB,RR,6,ub,rr)
        self.assertEqual(ret,rr);self.assertIsNone(d7['custody'])
        self.assertEqual(d7['pair']['entries'],d2['pair']['entries'])
        target,d8=ub_stage(d7,RR,GG,7,ret,later)
        self.assertEqual(target,later)
    @unittest.skipUnless(RECEIPT.exists(),'actual native six-world receipt')
    def test_native(self):
        log=(RECEIPT/'log').read_text()
        for x in ('TRANSFER heart-soul emerald generation=4','TRANSFER emerald unbound generation=5','TRANSFER unbound radical-red generation=6','RESIDENT MIXED UB PREWARM'):
            self.assertIn(x,log)
        self.assertEqual(log.count('RESIDENT WARP native walk-out complete'),6)
        self.assertNotIn('REFUSED',log)
        self.assertEqual((RECEIPT/'rr-return.sav').read_bytes(),(RECEIPT/'rr-native.sav').read_bytes())
        initial=(RECEIPT/'ub-arrival.sav').read_bytes();native=(RECEIPT/'ub-native.sav').read_bytes()
        self.assertEqual(escape_checkpoint(native),(False,(4,10,3,4),2))
        self.assertEqual(ub_records(native),(2,ub_records(initial)[1]))
if __name__=='__main__':unittest.main()
