"""R150 actual native RR imported Spiritle battle, ordinary Save and cold."""
import os,json,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_spiritle_rr_battle import *
from test_xgba_three_resident_prepared import PreparedThree
@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R150_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'exact private native R150 receipt required')
class PrimaryRrSpiritleBattle(unittest.TestCase):
    def test_actual_native_damage(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R150_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'r149/owner.json';original=prior.read_bytes()
        path=f.path.with_name('primary-rr-battle-owner.json');path.write_bytes(original);path.chmod(0o600)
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


        old=PrimaryRrSpiritleReturnOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm)
        v=tuple((live/n).read_bytes() for n in ('before.bin','battle-before.bin','battle-mid.bin','battle-after.bin','saved.bin','stable.bin','cold/cold.bin'))
        new_native=read(rp,r.original,flash(v[4]))
        new=PrimaryRrSpiritleBattleOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm,rr_party_after=new_native.party)
        s0,fl0,sha0,bag0=old.recover_joint()
        self.assertEqual((sha0,s0.active,s0.generation),(R149_FINAL,RR,57))
        self.assertEqual(native_rr_startle(*v[1:4])['sandygast_hp'],(21,14))
        for i in range(len(v)):
            bad=list(v);bad[i]=bytes(len(bad[i]))
            with self.assertRaises(ValueError):new.register_rr_battle(old,*bad)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_rr_battle(old,*v)
        self.assertEqual(path.read_bytes(),original)
        receipt=new.register_rr_battle(old,*v);s1,fl1,sha1,bag1=new.recover_joint()
        self.assertEqual(receipt,'955d3dda2b655fab75f6031426ec17949003aa153828fe9958f8fc77cfad1eb0')
        self.assertEqual((s1.active,s1.generation,fl1[GG],fl1[HNS],bag1.buckets,bag1.shared),(RR,58,fl0[GG],fl0[HNS],bag0.buckets,BALL_REWARD))
        self.assertEqual(tuple((x.identity,x.position) for x in s1.entries),tuple((x.identity,x.position) for x in s0.entries))
        self.assertEqual(prior.read_bytes(),original)
        print('R150 owner',receipt,'Quilava rev',new.quilava_revision,'Ghost canonical Spiritle',digest(new.spiritile.revision(4).canonical))
        if os.getenv('XGBA_R150_PRIVATE_OUTPUT'):Path(os.environ['XGBA_R150_PRIVATE_OUTPUT']).write_bytes(path.read_bytes())

if __name__=="__main__":unittest.main()
