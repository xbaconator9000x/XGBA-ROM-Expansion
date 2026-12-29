"""R149 actual primary route native frozen readback and cold owner."""
import os,json,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_spiritle_rr_native_return import *
from test_xgba_three_resident_prepared import PreparedThree
@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R149_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'exact private native R149 receipt required')
class PrimaryRrSpiritleReturn(unittest.TestCase):
    def test_actual_native_return(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R149_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'r148-rr/owner.json';original=prior.read_bytes()
        path=f.path.with_name('primary-rr-return-owner.json');path.write_bytes(original);path.chmod(0o600)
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

        old=ReviewedRrSpiritleOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm)
        new=PrimaryRrSpiritleReturnOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm)

        s0,fl0,sha0,bag0=old.recover_joint()
        self.assertEqual((sha0,s0.active,s0.generation),(R148,HNS,54))
        portal=tuple((live/n).read_bytes() for n in ('before.bin','portal-save.bin','portal-stable.bin'))
        with self.assertRaises(ValueError):new.ordinary_hns_portal(old,portal[0],bytes(len(portal[1])),portal[2])
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.ordinary_hns_portal(old,*portal)
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(new.ordinary_hns_portal(old,*portal),PORTAL_OWNER)
        run=live/'live'
        raw={k:(run/(k+'.bin')).read_bytes() for k in ('gg-before','gg-frozen','rr-boarded','rr-frozen','hns-request')}
        oam={'hns-request':tuple((run/('hns-boarded.'+n)).read_bytes() for n in ('oam','vram'))}
        _,out,fl,bag,candidate=new.prepare_rr_return(raw,oam)
        self.assertEqual(digest(candidate),'45f4e48cd4b84e8b4e4218cc1686a5ddf5322eec5d8bfede65502a9f24a91245')
        self.assertEqual(candidate,(run/'rr-staged.bin').read_bytes())
        # Explicit exact RR selector lane; unknown/old or wrong world is refused.
        oldf,witness=new._bag_witness(RR,raw['rr-frozen'])
        for wrong in (bytes(32),bytes.fromhex(RR_MOUNT)):
            forged=witness[:4]+wrong+witness[36:]
            with self.assertRaises(ValueError):live_read(RR,r.original,oldf,forged,portal=True,allow_pc_selector=True,allow_selector_portal=True,allow_common_rr=True)
        with self.assertRaises(ValueError):live_read(RR,r.original,oldf,witness,portal=True,allow_pc_selector=True,allow_selector_portal=True)
        with self.assertRaises(ValueError):live_read(GG,g.original,oldf,witness,allow_pc_selector=True,allow_common_rr=True)
        with self.assertRaises(ValueError):new.publish_rr_return(raw,oam,bytes(len(candidate)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.publish_rr_return(raw,oam,candidate)
        self.assertEqual(digest(path.read_bytes()),PORTAL_OWNER)
        self.assertEqual(new.publish_rr_return(raw,oam,candidate),ARRIVAL_OWNER)
        self.assertEqual((run/'hns-departure.bin').read_bytes(),(run/'hns-after.bin').read_bytes())
        self.assertEqual((run/'gg-before.bin').read_bytes(),(run/'gg-after.bin').read_bytes())
        v=tuple((run/n).read_bytes() for n in ('rr-arrival.bin','saved.bin','stable.bin'))
        self.assertEqual(new.ordinary_rr_save(*v),'fd687974d4e05b49d6417713f8e4a6c78d1c9dfa9833c79f4e9d06769133209a')
        s1,fl1,sha1,bag1=new.recover_joint()
        self.assertEqual((s1.active,s1.generation,fl1[GG],bag1.buckets,bag1.shared,s1.entries),(RR,57,fl0[GG],bag0.buckets,BALL_REWARD,s0.entries))
        self.assertEqual(new.verify_cold_rr((run/'cold/cold.bin').read_bytes())['owner'],sha1)
        self.assertEqual(prior.read_bytes(),original)

if __name__=="__main__":unittest.main()
