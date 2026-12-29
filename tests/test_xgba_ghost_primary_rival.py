"""Exact R143 primary native rival mutation and fail-closed reconciliation."""
import os,json,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_ghost_primary_rival import *
from test_xgba_three_resident_prepared import PreparedThree

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R143_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private R143 exact native evidence required')
class PrimaryRival(unittest.TestCase):
    def test_native_primary_rival_and_refusals(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R143_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'XGBA-R142-primary-ghost-starter-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('primary-rival-owner.json');path.write_bytes(original);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        h,g,r=(f.owner.carts[w] for w in (HNS,GG,RR));hp,rp=(f.owner.profiles[w].native for w in (HNS,RR))
        card=read(hp,h.original,(base/'r138-live/saved.private.sav').read_bytes()).party[1]
        damage=read(hp,h.original,(base/'r138-live/damaged.private.sav').read_bytes()).party[1]
        rr_changed=read(rp,r.original,(base/'r140-live/saved.private.sav').read_bytes()).party[1]
        manifest=base/'r141-common-species/manifest.json'
        mounted,_=materialize(h.original,g.original,g.selector,manifest,'/tmp/yellow-scene-native/tools/compresSmol/compresSmol')
        a=(*args,card,damage,rr_changed,mounted,manifest)
        p=f.owner.profiles[GG].native
        sp=read(p,g.original,(base/'r142-starter/saved.private.sav').read_bytes()).party[2]
        v=tuple((live/n).read_bytes() for n in ('before.bin','postbattle-intermediate.bin','saved.bin','stable.bin','cold/cold.bin'))
        n=read(p,g.original,flash(v[2]))
        old=PrimaryGhostStarterOwner(*a,spiritile=sp)
        s,fl,sha,bag=old.recover_joint()
        self.assertEqual((sha,s.generation,s.active),(R142,46,GG))
        with self.assertRaises(ValueError):
            PrimaryGhostRivalOwner(*a,spiritile=sp,gg_chiko_after=old.gg_card,spiritle_after=n.party[2])
        new=PrimaryGhostRivalOwner(*a,spiritile=sp,gg_chiko_after=n.party[1],spiritle_after=n.party[2])
        self.assertEqual(new.starter.revision(4).canonical[84],5)
        self.assertEqual(unpack_record(new.starter.revision(4).canonical)[2]['A'][8:],bytes((35,40,0,0)))
        self.assertEqual(unpack_record(new.gg_rival_chiko)[2]['A'][8:],bytes((35,40,35,35)))
        self.assertEqual(unpack_record(new.gg_rival_spiritle)[2]['A'][8:],bytes((35,30,35,35)))
        for w in (RR,HNS):
            with self.assertRaises(ValueError):new.spiritile.revision(1).view(w)
        with self.assertRaises(ValueError):new.starter.revision(4).view(RR)
        for i in range(len(v)):
            wrong=list(v);wrong[i]=bytes(len(v[i]))
            with self.assertRaises(ValueError):new.register_primary_rival(old,*wrong)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_primary_rival(old,*v)
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(new.register_primary_rival(old,*v),'21bc3c38deb9020275ad3a1b458b24de7e2291f2a3a321531f04ed7f870ae781')
        end,ef,_,eb=new.recover_joint()
        self.assertEqual((end.generation,end.active,ef[RR],ef[HNS],eb.shared,eb.buckets),(47,GG,fl[RR],fl[HNS],BALL_REWARD,bag.buckets))
        self.assertEqual(tuple(x for x in end.entries if x.identity not in (SPIRITILE_UID,STARTER_UID)),
                         tuple(x for x in s.entries if x.identity not in (SPIRITILE_UID,STARTER_UID)))
        self.assertEqual(read(p,g.original,ef[GG]).storage,read(p,g.original,fl[GG]).storage)
        self.assertEqual(digest(ef[GG]),RIVAL_FLASH)
        with self.assertRaises(ValueError):new.register_primary_rival(old,*v)
        self.assertEqual(prior.read_bytes(),original)
if __name__=='__main__':unittest.main()
