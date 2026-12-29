"""Exact native R137 acquisition witness; no starter or story injection."""
import json,os,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_same_player_starter import *
from test_xgba_three_resident_prepared import PreparedThree

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R137_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private exact native starter receipts required')
class NativeStarter(unittest.TestCase):
    def test_acquisition_and_cold_fail_closed(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R137_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'XGBA-R136-native-discard-return-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('starter.json');path.write_bytes(original);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        old=StarterOwner(*args)
        s,fl,sha,bag=old.recover_joint()
        self.assertEqual((sha,s.generation,s.active),(R136,32,RR))
        def snap(n):return (live/(n+'.bin')).read_bytes()
        raw={'rr-request':snap('source-request-0'),'hns-frozen':snap('target-frozen-0'),'hns-boarded':snap('hns-boarded'),
             'gg-frozen':snap('other-frozen-0'),'gg-boarded':snap('gg-boarded')}
        oam={'hns-boarded':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
        with self.assertRaises(ValueError):old.publish_hns_starter(raw,oam,bytes(len(snap('target-staged-0'))))
        self.assertEqual(old.publish_hns_starter(raw,oam,snap('target-staged-0')),ARRIVAL)
        arrived,af,_,ab=old.recover_joint()
        self.assertEqual((arrived.entries,ab.shared,ab.buckets),(s.entries,(),bag.buckets))
        self.assertEqual(af,fl)
        saved,stable,cold=snap('saved'),snap('stable'),(live/'cold/cold.bin').read_bytes()
        card=read(old.profiles[HNS].native,old.carts[HNS].original,flash(saved)).party[1]
        with self.assertRaises(ValueError):AcquiredStarterOwner(*args,bytes(100))
        new=AcquiredStarterOwner(*args,card)
        checkpoint=path.read_bytes()
        altered=bytearray(cold);altered[-1]^=1
        with self.assertRaises(ValueError):new.register_starter(old,saved,stable,bytes(altered))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_starter(old,saved,stable,cold)
        self.assertEqual(path.read_bytes(),checkpoint)
        self.assertEqual(new.register_starter(old,saved,stable,cold),'c6943994d95fda955690bf80824c83c47390f68e0097ae97fde5d68ba4b7ec4f')
        final,ff,_,fb=new.recover_joint()
        self.assertEqual((final.generation,final.active,len(final.entries),fb.shared,fb.buckets),(34,HNS,3,POTION,bag.buckets))
        self.assertEqual(tuple(x for x in final.entries if x.identity!=STARTER_UID),s.entries)
        self.assertEqual((ff[RR],ff[GG]),(fl[RR],fl[GG]))
        for world in (RR,GG):
            with self.assertRaises(ValueError):make(world,final.generation,final.boxes,final.entries,new.bindings,final.caches)
        with self.assertRaises(ValueError):new.register_starter(old,saved,stable,cold)
        self.assertEqual(prior.read_bytes(),original)

if __name__=='__main__':unittest.main()
