"""R153 genuine re-deposit from gen63 and fail-closed boxed transfer guard."""
import os,json,gzip,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_hns_spiritle_boxed_departure import *
from test_xgba_three_resident_prepared import PreparedThree
@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R153_LIVE','XGBA_R152_LIVE','XGBA_R151_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'exact private native receipts required')
class PrimaryBoxedDeparture(unittest.TestCase):
    def test_actual_native_boxed_departure(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R151_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=Path(os.environ['XGBA_R152_LIVE'])/'withdrawal-owner.json.gz';original=gzip.decompress(prior.read_bytes())
        path=f.path.with_name('primary-rr-hns-owner.json');path.write_bytes(original);path.chmod(0o600)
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



        old_native=read(rp,r.original,(base/'r150/saved.private.sav').read_bytes())
        current=read(rp,r.original,(live/'portal.private.sav').read_bytes())
        old=PrimarySpiritleHnsReturnAfterBattle(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm,rr_party_after=old_native.party,rr_portal_party=current.party)
        proof=Path(os.environ['XGBA_R152_LIVE']);deposit=read(hp,h.original,(proof/'deposit.private.sav').read_bytes())
        new=PrimaryBoxedDepartureOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm,rr_party_after=old_native.party,rr_portal_party=current.party,deposit_party=deposit.party,spiritle_box=deposit.boxed[0][1])

        s0,fl0,sha0,bag0=new.recover_joint()
        self.assertEqual((sha0,s0.active,s0.generation),(WITHDRAW_OWNER,HNS,63))
        proof3=Path(os.environ['XGBA_R153_LIVE'])
        before=gzip.decompress((proof/'withdrawal-cold.bin.gz').read_bytes())
        saved,cold=(gzip.decompress((proof3/(n+'.bin.gz')).read_bytes()) for n in ('deposit','deposit-cold'))
        with self.assertRaises(ValueError):new.ordinary_redeposit(before,saved,bytes(len(cold)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.ordinary_redeposit(before,saved,cold)
        self.assertEqual(path.read_bytes(),original)
        h64=new.ordinary_redeposit(before,saved,cold)
        ss,ff,hs,bb=new.recover_joint()
        self.assertEqual((h64,hs,ss.active,ss.generation),('c8c09b3c259bb4a8a13026ff56509e8125482b23f8455faf73293efddafeeab9','c8c09b3c259bb4a8a13026ff56509e8125482b23f8455faf73293efddafeeab9',HNS,64))
        self.assertEqual((ff[RR],ff[GG],bb.shared,bb.buckets),(fl0[RR],fl0[GG],bag0.shared,bag0.buckets))
        self.assertEqual(next(e.position for e in ss.entries if e.identity==SPIRITILE_UID),Logical('box',0))
        self.assertEqual(next(e.canonical for e in ss.entries if e.identity==SPIRITILE_UID),next(e.canonical for e in s0.entries if e.identity==SPIRITILE_UID))
        for world in (RR,GG):
            with self.assertRaisesRegex(ValueError,'no reviewed native Spiritle boxed'):require_reviewed_box_target(new,world)
            window=project(ss,new.profiles[world].native,0,new.bindings)
            self.assertIn((0,SPIRITILE_UID),window.escrow)
            self.assertNotIn(SPIRITILE_UID,{x.identity for x in window.native})
            self.assertEqual(len([e for e in ss.entries if e.identity==SPIRITILE_UID]),1)
        self.assertEqual(digest(path.read_bytes()),hs)
        self.assertEqual(gzip.decompress(prior.read_bytes()),original)
        if os.getenv('XGBA_R153_WRITE_PRIVATE')=='1':
            raw=path.read_bytes();file=proof3/'owner.json.gz'
            file.write_bytes(gzip.compress(raw,mtime=0));print('gen64',digest(raw),digest(file.read_bytes()))
if __name__=='__main__':unittest.main()
