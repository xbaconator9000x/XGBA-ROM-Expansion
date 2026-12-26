"""Exact seven-context native mixed owner and original Talrega local pair."""
import os,copy,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_mixed_od import *
FIX=Path(os.getenv('XGBA_MIXED_EE_FIXTURES','/not-provided'))
BOOT=os.getenv('XGBA_MIXED_EE_GG_BOOT')
RECEIPT=Path(os.getenv('XGBA_MIXED_OD_RECEIPT','/not-provided'))
class MixedOD(unittest.TestCase):
    def test_wrong_seed(self):
        with self.assertRaises(ValueError):prepare_od(bytes(131072),bytes(131072))
    @unittest.skipUnless(FIX.exists() and BOOT,'exact private fixtures')
    def test_seven_contexts(self):
        g=Path(BOOT).read_bytes();r=(FIX/'R65/normal-town.sav').read_bytes();later=(FIX/'R68/r68-play2/rival-actual.sav').read_bytes()
        seeds=[(FIX/n).read_bytes() for n in ('fr-first.private.sav','hns-new-bark.seed.sav','ee-first.private.sav','ub-first.private.sav','od-first.private.sav')]
        f,h,e,u,o,d=initialize_od(g,r,*seeds,later,1)
        rr,d2=od_stage(d,GG,RR,1,later,r);fr,d3=od_stage(d2,RR,FR,2,rr,f)
        hs,d4=od_stage(d3,FR,HNS,3,fr,h);ee,d5=od_stage(d4,HNS,EE,4,hs,e)
        ub,d6=od_stage(d5,EE,UB,5,ee,u);od,d7=od_stage(d6,UB,OD,6,ub,o)
        self.assertEqual(od_records(od)[1],list(od_roster(seeds[-1]).party)+[od_card(partida(rr,RR_LAYOUT)[1][0])])
        self.assertEqual(d7['custody']['record_sha256'],d6['custody']['record_sha256'])
        for args in ((OD,GG,7,od,later),(OD,RR,6,od,rr),(OD,RR,7,od,rr[:-1])):
            with self.assertRaises(ValueError):od_stage(d7,*args)
        bad=copy.deepcopy(d7);bad['od']['local']['records'][0]='00'*100
        with self.assertRaises(ValueError):od_stage(bad,OD,RR,7,od,rr)
        bad=copy.deepcopy(d7);bad['custody']['record_sha256']='0'*64
        with self.assertRaises(ValueError):od_stage(bad,OD,RR,7,od,rr)
        ret,d8=od_stage(d7,OD,RR,7,od,rr)
        self.assertEqual(ret,rr);self.assertIsNone(d8['custody'])
        self.assertEqual(d8['pair']['entries'],d2['pair']['entries'])
        self.assertEqual(d8['od']['local'],d7['od']['local'])
        target,d9=od_stage(d8,RR,GG,8,ret,later)
        self.assertEqual(target,later)
    @unittest.skipUnless(RECEIPT.exists(),'actual native seven-world receipt')
    def test_native(self):
        log=(RECEIPT/'log').read_text()
        for x in ('TRANSFER heart-soul emerald generation=4','TRANSFER emerald unbound generation=5','TRANSFER unbound odyssey generation=6','TRANSFER odyssey radical-red generation=7','TRANSFER radical-red odyssey generation=8','TRANSFER odyssey heart-soul generation=9','RESIDENT MIXED OD PREWARM'):
            self.assertIn(x,log)
        self.assertEqual(log.count('RESIDENT WARP native walk-out complete'),9)
        self.assertNotIn('REFUSED',log)
        self.assertEqual((RECEIPT/'rr-return.sav').read_bytes(),(RECEIPT/'rr-native.sav').read_bytes())
        initial=(RECEIPT/'od-arrival.sav').read_bytes();native=(RECEIPT/'od-native.sav').read_bytes()
        self.assertEqual(od_records(native),(2,od_records(initial)[1]))
        self.assertEqual((RECEIPT/'od-revisit.sav').read_bytes(),native)
        self.assertEqual((RECEIPT/'hns-home.sav').read_bytes(),(RECEIPT/'hns-native.sav').read_bytes())
        self.assertEqual([u16(m,32) for m in od_records(native)[1]],[353,354,155])
if __name__=='__main__':unittest.main()
