"""Exact R142 primary acquisition, reject diagnostic and false destination."""
import os,json,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_ghost_primary_starter import *
from test_xgba_three_resident_prepared import PreparedThree

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R142_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private R142 exact native evidence required')
class PrimaryStarter(unittest.TestCase):
    def test_native_primary_starter_and_refusals(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R142_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'XGBA-R141-common-ghost-species-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('primary-starter-owner.json');path.write_bytes(original);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        h,g,r=(f.owner.carts[w] for w in (HNS,GG,RR));hp,rp=(f.owner.profiles[w].native for w in (HNS,RR))
        card=read(hp,h.original,(base/'r138-live/saved.private.sav').read_bytes()).party[1]
        damage=read(hp,h.original,(base/'r138-live/damaged.private.sav').read_bytes()).party[1]
        rr_changed=read(rp,r.original,(base/'r140-live/saved.private.sav').read_bytes()).party[1]
        manifest=base/'r141-common-species/manifest.json'
        mounted,_=materialize(h.original,g.original,g.selector,manifest,'/tmp/yellow-scene-native/tools/compresSmol/compresSmol')
        a=(*args,card,damage,rr_changed,mounted,manifest)
        old=CommonGhostOwner(*a);s,fl,sha,bag=old.recover_joint()
        self.assertEqual((sha,s.generation,s.active),(R141,45,GG))
        v=tuple((live/n).read_bytes() for n in ('before.bin','saved.bin','stable.bin','cold/cold.bin'))
        p=old.profiles[GG].native
        new_card=read(p,g.original,flash(v[1])).party[2]
        d=read(p,g.original,flash((base/'r141-review/saved.bin').read_bytes())).party[2]
        self.assertEqual(uid(d),DIAGNOSTIC_UID)
        with self.assertRaises(ValueError):PrimaryGhostStarterOwner(*a,spiritile=d)
        new=PrimaryGhostStarterOwner(*a,spiritile=new_card)
        for w in (RR,HNS):
            with self.assertRaises(ValueError):new.spiritile.revision(0).view(w)
        self.assertEqual(new.spiritile.species,SPIRITILE_CANON)
        for i in range(4):
            wrong=list(v);wrong[i]=bytes(len(v[i]))
            with self.assertRaises(ValueError):new.register_primary_starter(old,*wrong)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_primary_starter(old,*v)
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(new.register_primary_starter(old,*v),'2ba554a4502eee528c5744972f416b8bdb362ce19f5036eb759aedf5e6f20e45')
        end,ef,_,eb=new.recover_joint()
        self.assertEqual((end.generation,end.active,ef[RR],ef[HNS],eb.shared,eb.buckets),(46,GG,fl[RR],fl[HNS],(),bag.buckets))
        self.assertEqual(tuple(x for x in end.entries if x.identity!=SPIRITILE_UID),s.entries)
        self.assertFalse(any(x.identity==DIAGNOSTIC_UID for x in end.entries))
        self.assertEqual((read(p,g.original,ef[GG]).party,read(p,g.original,ef[GG]).storage),
                         ((*read(p,g.original,fl[GG]).party,new_card),read(p,g.original,fl[GG]).storage))
        self.assertEqual(digest(ef[GG]),SPIRITILE_FLASH)
        with self.assertRaises(ValueError):new.register_primary_starter(old,*v)
        self.assertEqual(prior.read_bytes(),original)
if __name__=='__main__':unittest.main()
