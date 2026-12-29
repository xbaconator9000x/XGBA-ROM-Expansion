"""Exact actual three-world native evidence, private owner replay/CAS."""
import os,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_same_player_three_owner import *
import test_xgba_three_resident_prepared as fixture

@unittest.skipUnless(os.getenv('XGBA_R133_LIVE') and os.getenv('XGBA_R130_ROOT') and os.getenv('XGBA_R128_PAIR') and os.getenv('XGBA_R128_INPUTS') and os.getenv('XGBA_R128_OWNER'),'private exact three-world native evidence')
class ThreeNative(unittest.TestCase):
    def test_migrate_three_native_transfers_saves_cold_and_nonadjacent_readmission(self):
        f=fixture.PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R133_LIVE']);gp=base/'r132-gg-new'
        prior=base/'XGBA-R132-scoped-return-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('three-owner.json');path.write_bytes(original);path.chmod(0o600)
        old=ReturnOwner(path,f.extended,tuple(f.owner.carts.values()),t);prev,oldflash,oldsha,oldbag=old.recover_joint()
        owner=ThreeOwner(path,f.extended,tuple(f.owner.carts.values()),t,dict(oldbag.buckets)[GG])
        blank=(gp/'ghost-native-seed.sav').read_bytes();seed=(gp/'ghost-sealed-first-visit.sav').read_bytes();cold=(gp/'cold/cold.bin').read_bytes()
        with self.assertRaises(ValueError):owner.register_fresh(old,blank,bytes(len(seed)),cold)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):owner.register_fresh(old,blank,seed,cold)
        self.assertEqual(path.read_bytes(),original)
        receipt=owner.register_fresh(old,blank,seed,cold)
        self.assertEqual(receipt,'78716e42ba76f8c196b0995c052b2094695e4c79c12a43e977caa5f42de3ef19')
        with self.assertRaises(ValueError):old.recover_joint()
        s,fl,_,bag=owner.recover_joint();self.assertEqual(s.entries,prev.entries)
        self.assertEqual((fl[RR],fl[HNS],digest(fl[GG])),(oldflash[RR],oldflash[HNS],GG_SEED))
        self.assertEqual(dict(bag.buckets)[GG],())
        self.assertEqual(owner.identity['retired_ghost_bucket'],digest(stable(dict(oldbag.buckets)[GG])))
        def snap(k):return (live/(k+'.bin')).read_bytes()
        oam={'hns-boarded':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
        raw={'rr-request':snap('source-request-0'),'gg-frozen':snap('target-frozen-0'),'gg-boarded':snap('gg-boarded'),
             'hns-frozen':snap('other-frozen-0'),'hns-boarded':snap('hns-boarded')}
        bad=dict(raw);bad['hns-frozen']=bytes(len(raw['hns-frozen']))
        with self.assertRaises(ValueError):owner.prepare_ghost(bad,oam)
        self.assertEqual(owner.prepare_ghost(raw,oam)[-1],snap('target-staged-0'))
        receipt=owner.publish_ghost(raw,oam,snap('target-staged-0'))
        self.assertEqual(receipt,'c776c53c360e093590053557e5443a122995b670afcb033e98b8485f4cf467df')
        receipt=owner.ordinary_ghost_save(snap('saved-0'),snap('stable-0'))
        self.assertEqual(receipt,'6e223a43f9c6a376cec40bb59b99adee7fbc1a2dd414151fddf72ff9417a50ae')
        self.assertEqual(owner.verify_cold_ghost((live/'cold-ghost/cold.bin').read_bytes())['snapshot'],
                         'f1753abcc643cb56bc2840daad2e465a80835e01b8a25fbb430517d10a5f5f3a')
        raw={'gg-request':snap('source-request-1'),'hns-frozen':snap('target-frozen-1'),'hns-boarded':snap('hns-boarded'),
             'rr-frozen':snap('other-frozen-1'),'rr-departure':snap('source-departure-0')}
        self.assertEqual(owner.prepare_hns_after_ghost(raw,oam)[-1],snap('target-staged-1'))
        receipt=owner.publish_hns_after_ghost(raw,oam,snap('target-staged-1'))
        self.assertEqual(receipt,'3a209778ebf8aabfa3831f67ab7bc508694ce28d87808d961138730bd9653c98')
        receipt=owner.ordinary_second_hns_save(snap('saved-1'),snap('stable-1'))
        self.assertEqual(receipt,'31e315b3857d30a039e36343c0a63c8c055362963b2b024febf6efbce38f9d31')
        self.assertEqual(owner.verify_cold_final_hns((live/'cold-hns/cold.bin').read_bytes())['snapshot'],
                         '320ed364c259d4d33a705c08288f33dc7e6f038a38a7668e5abc7e8501db0e2d')
        s,fl,_,bag=owner.recover_joint();self.assertEqual(s.entries,prev.entries)
        for w in (RR,GG,HNS):
            n=read(owner.profiles[w].native,owner.carts[w].original,fl[w]);verify_same(t,capture(w,owner.carts[w].original,fl[w]))
            self.assertEqual((uid(n.party[0]),same_owner(t,n.party[0])),('16c5ee1caeb583ce',True))
            self.assertEqual((n.boxed[0][0],uid(n.boxed[0][1]),same_owner(t,n.boxed[0][1])),(1,'e9b1efe2169d8aa7',False))
        self.assertEqual(dict(bag.buckets)[HNS],LOCAL);self.assertEqual(fl[RR],oldflash[RR])
        self.assertEqual(snap('source-departure-0'),snap('other-frozen-1'))
        self.assertEqual(snap('source-departure-0'),snap('target-frozen-2'))
        self.assertEqual(snap('source-departure-1'),snap('other-frozen-2'))
        self.assertEqual(prior.read_bytes(),original)

if __name__=='__main__':unittest.main()
