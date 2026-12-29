"""Actual isolated native RR sidecar readback; primary H&S stays unchanged."""
import os,json,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_common_rr_spiritle_mount import *
from test_xgba_three_resident_prepared import PreparedThree
@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R148_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'exact private RR receipt required')
class RrSpiritleReview(unittest.TestCase):
    def test_isolated_mount_readback_no_primary_travel(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R148_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'r147-name/owner.json';original=prior.read_bytes()
        path=f.path.with_name('rr-spiritle-owner.json');path.write_bytes(original);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        h,g,r=(f.owner.carts[w] for w in (HNS,GG,RR));hp,rp=(f.owner.profiles[w].native for w in (HNS,RR))
        card=read(hp,h.original,(base/'r138-live/saved.private.sav').read_bytes()).party[1]
        damage=read(hp,h.original,(base/'r138-live/damaged.private.sav').read_bytes()).party[1]
        rr_changed=read(rp,r.original,(base/'r140-live/saved.private.sav').read_bytes()).party[1]
        manifest=base/'r141-common-species/manifest.json';mounted,_=materialize(h.original,g.original,g.selector,manifest,'/tmp/yellow-scene-native/tools/compresSmol/compresSmol')
        a=(*args,card,damage,rr_changed,mounted,manifest);p=f.owner.profiles[GG].native
        sp=read(p,g.original,(base/'r142-starter/saved.private.sav').read_bytes()).party[2]
        n=read(p,g.original,(base/'r143-battle/saved.private.sav').read_bytes())
        origin=dict(spiritile=sp,gg_chiko_after=n.party[1],spiritle_after=n.party[2])
        hm=base/'r144-spiritle-pack/manifest.json';hmounted,_=materialize_spiritle(g.original,h.selector,hm)
        opts=dict(**origin,hns_mounted=hmounted,hns_manifest=hm)

        initial=read(hp,h.original,(base/'r146-battle/saved.private.sav').read_bytes())

        final=read(hp,h.original,(base/'r147-name/saved.private.sav').read_bytes())
        old=HnsSpiritleNameOwner(*a,**opts,party_after=initial.party,name_party=final.party)
        new=ReviewedRrSpiritleOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm)

        before,saved,stable,cold=( (live/n).read_bytes() for n in ('before.bin','saved.bin','stable.bin','cold/cold.bin'))
        s,fl,sha,bag=old.recover_joint()
        self.assertEqual((sha,s.active,s.generation),(R147_OWNER,HNS,53))
        isolated=new.prepare_isolated_rr(old)
        self.assertEqual(digest(isolated),RR_ISOLATED_FLASH)
        with self.assertRaises(ValueError):rr_spiritle_card(bytes(100))
        with self.assertRaises(ValueError):materialize_rr_spiritle(g.original,bytes(len(r.selector)),hm)
        for i in range(4):
            v=[before,saved,stable,cold];v[i]=bytes(len(v[i]))
            with self.assertRaises(ValueError):new.admit_isolated_rr(old,*v)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.admit_isolated_rr(old,before,saved,stable,cold)
        self.assertEqual(path.read_bytes(),original)
        receipt=new.admit_isolated_rr(old,before,saved,stable,cold)
        self.assertEqual(receipt,'4d46100cd2e97b430210bb95ae24446be495efd2aaec1f814f1a292c887d254e')
        # New selector remains fail-closed on generic live portal bag checks.
        with self.assertRaises(ValueError):new.verify_bag_snapshot(RR,cold)
        a,af,_,ab=new.recover_joint()
        self.assertEqual((a.generation,a.active,af,ab.shared,ab.buckets,a.entries),(54,HNS,fl,bag.shared,bag.buckets,s.entries))
        self.assertEqual(prior.read_bytes(),original)
        print('R148 scoped owner',receipt)
        if os.getenv('XGBA_R148_PRIVATE_OUTPUT'):Path(os.environ['XGBA_R148_PRIVATE_OUTPUT']).write_bytes(path.read_bytes())

if __name__=="__main__":unittest.main()
