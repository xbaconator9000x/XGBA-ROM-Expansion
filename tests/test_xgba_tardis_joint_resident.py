"""Actual native common host receipt: boxed origin + two native item changes."""
import os,sys,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_joint_resident import *
from xgba_tardis_pair_bag_live import region
from xgba_shared_pc_ledger import observe,uid
ROOT=Path(os.getenv('XGBA_JOINT_RESIDENT_RECEIPT','/not-provided'))
FIX=Path(os.getenv('XGBA_JOINT_BINDINGS','/not-provided'))
GD=os.getenv('XGBA_GHOST_GREY_DONOR');RD=os.getenv('XGBA_RADICAL_RED_DONOR')
class JointResident(unittest.TestCase):
    def test_bad_cli(self):
        with self.assertRaises(ValueError):main(['--joint-stage'])
    @unittest.skipUnless(FIX.exists() and GD and RD,'private exact inputs')
    def test_exact_bootstrap(self):
        g=(FIX/'XGBA-R76-native-boxed-private/ghost-boxed-normal.sav').read_bytes()
        r=(FIX/'XGBA-R73-evolved-return-private/native/rr-normal-evolved.sav').read_bytes()
        state,bs=initialize(FIX,GD,RD,g,r,1)
        self.assertEqual(state.pc.generation,1);self.assertEqual(state.bag.generation,1)
        self.assertEqual(tuple((m.identity,m.position.kind,m.position.index) for m in state.pc.owned),(('16c5ee1caeb583ce','party',0),('e9b1efe2169d8aa7','box',1)))
        self.assertEqual(state.bag.shared,(('item:POKE_BALL','single-use',10),))
        for x,y,n in ((r,g,1),(g,r,0),(g[:-1],r,1)):
            with self.assertRaises(ValueError):initialize(FIX,GD,RD,x,y,n)
    @unittest.skipUnless(ROOT.exists() and FIX.exists() and GD and RD,'actual native proof')
    def test_native_3_trips(self):
        log=(ROOT/'log').read_text()
        for x in ('TRANSFER ghost-grey radical-red generation=1','TRANSFER radical-red ghost-grey generation=2','TRANSFER ghost-grey radical-red generation=3',
                  'source live writes=76 target live writes=139','source live writes=37 target live writes=77','source live writes=76 target live writes=38'):
            self.assertIn(x,log)
        self.assertEqual(log.count('RESIDENT JOINT COMMIT'),3)
        self.assertEqual(log.count('RESIDENT WARP native walk-out complete'),3)
        self.assertNotIn('REFUSED',log)
        ps,bs,roms=registry(FIX,GD,RD)
        initial={}
        for n,w,g,count in (('gg-initial',GG,5,10),('rr-arrival',RR,5,10),('rr-native',RR,6,9),('gg-return',GG,5,9),('gg-native',GG,6,8),('rr-revisit',RR,6,8),('rr-final-native',RR,7,8)):
            raw=(ROOT/(n+'.sav')).read_bytes();snap=read(ps[w],roms[w],raw)
            self.assertEqual(snap.generation,g)
            self.assertEqual(tuple((m.identity,m.position.kind,m.position.index) for m in observe(snap,bs)),(('16c5ee1caeb583ce','party',0),('e9b1efe2169d8aa7','box',1)))
            if w in initial:self.assertEqual((snap.party,snap.boxed),initial[w])
            initial[w]=(snap.party,snap.boxed)
            shared,local=region(w).capture(roms[w],raw)
            self.assertEqual(shared,(('item:POKE_BALL','single-use',count),))
            self.assertEqual(local,(('key',68,1),) if w==GG else ())
        state=decode(json.loads((ROOT/'joint-final-ledger.json').read_text()),bs)
        self.assertEqual(state.pc.active,RR);self.assertEqual(state.pc.generation,4)
        self.assertEqual(state.bag.shared,(('item:POKE_BALL','single-use',8),))
        self.assertEqual([m.identity for m in state.pc.checkpoint(GG).observed],['16c5ee1caeb583ce'])
        self.assertEqual(state.pc.checkpoint(RR).flash_sha,digest((ROOT/'rr-revisit.sav').read_bytes()))
if __name__=='__main__':unittest.main()
