"""Exact R146 genuine native Startle/HP and walk friendship receipts."""
import os,json,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_spiritle_hns_battle import *
from test_xgba_three_resident_prepared import PreparedThree

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R146_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private R146 exact native evidence required')
class SpiritleBattle(unittest.TestCase):
    def test_native_startle_and_canonical_progression(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R146_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'r145-live/final-owner.private.json';original=prior.read_bytes()
        path=f.path.with_name('spiritle-battle-owner.json');path.write_bytes(original);path.chmod(0o600)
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
        old=HnsSpiritleReturnOwner(*a,**opts);s,fl,sha,bag=old.recover_joint()
        self.assertEqual((sha,s.generation,s.active),(R145,51,HNS))
        v=tuple((live/n).read_bytes() for n in ('before.bin','battle-before.bin','battle-after.bin','saved.bin','stable.bin','cold/cold.bin'))
        self.assertEqual(native_startle(v[1],v[2])['hoppip_hp'],(15,9))
        a0=read(hp,h.original,fl[HNS]);b0=read(hp,h.original,flash(v[3]))
        with self.assertRaises(ValueError):HnsSpiritleBattleOwner(*a,**opts,party_after=a0.party)
        new=HnsSpiritleBattleOwner(*a,**opts,party_after=b0.party)
        self.assertEqual(digest(new.spiritile.revision(2).canonical),GG_SPIRITLE_BATTLE)
        with self.assertRaises(ValueError):new.spiritile.revision(2).view(RR)
        for i in range(len(v)):
            wrong=list(v);wrong[i]=bytes(len(v[i]))
            with self.assertRaises(ValueError):new.register_hns_wild_battle(old,*wrong)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_hns_wild_battle(old,*v)
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(new.register_hns_wild_battle(old,*v),'62a3c1f50824f58ac61e3d8b777ee3bc928b5303fee195c0c370582a369906ad')
        end,ef,_,eb=new.recover_joint()
        self.assertEqual((end.generation,end.active,ef[RR],ef[GG],eb.shared,eb.buckets),(52,HNS,fl[RR],fl[GG],BALL_REWARD,bag.buckets))
        self.assertEqual(tuple((x.identity,x.position) for x in end.entries),tuple((x.identity,x.position) for x in s.entries))
        self.assertEqual(read(hp,h.original,ef[HNS]).storage,a0.storage)
        self.assertEqual(digest(ef[HNS]),BATTLE_FLASH)
        with self.assertRaises(ValueError):new.register_hns_wild_battle(old,*v)
        self.assertEqual(prior.read_bytes(),original)
if __name__=='__main__':unittest.main()
