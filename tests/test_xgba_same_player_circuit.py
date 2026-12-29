"""Replay exact native R134 circuit stage/Save and independent cold receipt."""
import os,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_same_player_three_owner import *
import test_xgba_three_resident_prepared as fixture

@unittest.skipUnless(os.getenv('XGBA_R134_LIVE') and os.getenv('XGBA_R130_ROOT') and os.getenv('XGBA_R128_PAIR') and os.getenv('XGBA_R128_INPUTS') and os.getenv('XGBA_R128_OWNER'),'private exact R134 native circuit evidence')
class CircuitNative(unittest.TestCase):
    def test_exact_prior_owner_actual_nonaligned_departure_stage_save_and_cold(self):
        f=fixture.PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R134_LIVE'])
        prior=base/'XGBA-R133-three-same-player-owner-private.json';original=prior.read_bytes()
        self.assertEqual((live/'final-owner-1.private.json').read_bytes(),original)
        path=f.path.with_name('circuit-owner.json');path.write_bytes(original);path.chmod(0o600)
        from json import loads
        oldbag=loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']
        retired=tuple(tuple(x) for x in dict(oldbag['buckets'])[GG])
        owner=ThreeOwner(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        s,fl,sha,bag=owner.recover_joint()
        self.assertEqual(sha,'31e315b3857d30a039e36343c0a63c8c055362963b2b024febf6efbce38f9d31')
        def snap(k):return (live/(k+'.bin')).read_bytes()
        raw={'hns-request':snap('source-request-2'),'rr-frozen':snap('target-frozen-2'),'rr-departure':snap('source-departure-0'),
             'gg-frozen':snap('other-frozen-2'),'gg-departure':snap('source-departure-1')}
        wrong=dict(raw);wrong['rr-departure']=wrong['gg-departure']
        with self.assertRaises(ValueError):owner.prepare_rr_after_three(wrong)
        self.assertEqual(owner.prepare_rr_after_three(raw)[-1],snap('target-staged-2'))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):owner.publish_rr_after_three(raw,snap('target-staged-2'))
        self.assertEqual(owner.recover_joint()[2],sha)
        receipt=owner.publish_rr_after_three(raw,snap('target-staged-2'))
        self.assertEqual(receipt,'dc38b273e87dbb1318c05ef57b410fda768424d4a56da59003b66e262ba7e96a')
        saved,stable=snap('saved-2'),snap('stable-2')
        receipt=owner.ordinary_rr_circuit_save(saved,stable)
        self.assertEqual(receipt,'a67e822c77924b1d6bc537ef2e76981ddbd50b73fa390e83a526bb87cca5b1a7')
        self.assertEqual(owner.verify_cold_circuit_rr((live/'cold-rr/cold.bin').read_bytes())['snapshot'],
                         'dba59f9125e837241847adfeaf1810c9209661a67af91ce18009db1d581db38b')
        st,fs,_,b=owner.recover_joint();self.assertEqual(st.entries,s.entries)
        self.assertEqual((fs[GG],fs[HNS]),(fl[GG],fl[HNS]))
        self.assertEqual(dict(b.buckets)[HNS],LOCAL)
        for w in (RR,GG,HNS):
            c=owner.carts[w];n=read(owner.profiles[w].native,c.original,fs[w]);verify_same(t,capture(w,c.original,fs[w]))
            self.assertEqual((uid(n.party[0]),same_owner(t,n.party[0])),('16c5ee1caeb583ce',True))
            self.assertEqual((n.boxed[0][0],uid(n.boxed[0][1]),same_owner(t,n.boxed[0][1])),(1,'e9b1efe2169d8aa7',False))
        self.assertEqual(prior.read_bytes(),original)

if __name__=='__main__':unittest.main()
