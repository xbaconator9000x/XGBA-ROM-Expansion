"""R151 actual primary native RR→H&S return, source friendship and cold custody."""
import os,json,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_spiritle_rr_hns_return import *
from test_xgba_three_resident_prepared import PreparedThree
@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R151_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'exact private native R151 receipts required')
class PrimarySpiritleHnsReturn(unittest.TestCase):
    def test_actual_native_hns_return(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R151_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'r150/owner.json';original=prior.read_bytes()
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
        old=PrimaryRrSpiritleBattleOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm,rr_party_after=old_native.party)
        new=PrimarySpiritleHnsReturnAfterBattle(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm,rr_party_after=old_native.party,rr_portal_party=current.party)

        s0,fl0,sha0,bag0=old.recover_joint();self.assertEqual((sha0,s0.active,s0.generation),(R150_OWNER,RR,58))
        portal=tuple((live/n).read_bytes() for n in ('before.bin','portal-save.bin','portal-stable.bin'))
        with self.assertRaises(ValueError):new.ordinary_rr_portal(old,portal[0],bytes(len(portal[1])),portal[2])
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.ordinary_rr_portal(old,*portal)
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(new.ordinary_rr_portal(old,*portal),R151_PORTAL_OWNER)
        run=live/'live'
        raw={k:(run/(k+'.bin')).read_bytes() for k in ('rr-request','gg-before','gg-frozen','hns-boarded','hns-frozen')}
        oam={'hns-boarded':tuple((run/('hns-boarded.'+n)).read_bytes() for n in ('oam','vram'))}
        _,_,_,_,candidate=new.prepare_hns_return_after_battle(raw,oam)
        self.assertEqual(digest(candidate),R151_HNS_STAGE)
        self.assertEqual(candidate,(run/'hns-staged.bin').read_bytes())
        with self.assertRaises(ValueError):new.publish_hns_return_after_battle(raw,oam,bytes(len(candidate)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.publish_hns_return_after_battle(raw,oam,candidate)
        self.assertEqual(digest(path.read_bytes()),R151_PORTAL_OWNER)
        self.assertEqual(new.publish_hns_return_after_battle(raw,oam,candidate),R151_ARRIVAL_OWNER)
        self.assertEqual((run/'rr-departure.bin').read_bytes(),(run/'rr-after.bin').read_bytes())
        self.assertEqual((run/'gg-before.bin').read_bytes(),(run/'gg-after.bin').read_bytes())
        v=tuple((run/n).read_bytes() for n in ('hns-arrival.bin','saved.bin','stable.bin'))
        self.assertEqual(new.ordinary_hns_save_after_battle(*v),R151_FINAL_OWNER)
        s1,fl1,sha1,bag1=new.recover_joint()
        self.assertEqual((s1.active,s1.generation,fl1[GG],digest(fl1[RR]),bag1.buckets,bag1.shared),(HNS,61,fl0[GG],R151_PORTAL_FLASH,bag0.buckets,BALL_REWARD))
        self.assertEqual(tuple((e.identity,e.position) for e in s1.entries),tuple((e.identity,e.position) for e in s0.entries))
        self.assertEqual(new.verify_hns_cold_after_battle((run/'cold/cold.bin').read_bytes())['owner'],sha1)
        n=read(new.profiles[HNS].native,new.carts[HNS].original,fl1[HNS]);self.assertEqual([unpack_record(x)[2]['G'][9] for x in n.party],[63,74,72])
        self.assertEqual(unpack_record(n.party[2])[2]['A'][8],31)
        self.assertEqual(prior.read_bytes(),original)

if __name__=="__main__":unittest.main()
