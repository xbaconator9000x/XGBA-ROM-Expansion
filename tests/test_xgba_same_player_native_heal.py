"""Native R138 receipt validation, chronology and refusal checks."""
import json,os,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_same_player_native_heal import *
from test_xgba_three_resident_prepared import PreparedThree

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R138_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private exact native heal evidence required')
class NativeHeal(unittest.TestCase):
    def test_real_damage_and_heal_and_refusals(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R138_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'XGBA-R137-native-elm-starter-owner-private.json';initial=prior.read_bytes()
        path=f.path.with_name('heal-owner.json');path.write_bytes(initial);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        c=f.owner.carts[HNS];p=f.owner.profiles[HNS].native
        def snap(n):return (live/n).read_bytes()
        card=read(p,c.original,(base/'r137-live/saved.private.sav').read_bytes()).party[1]
        damage=read(p,c.original,flash(snap('damaged.bin'))).party[1]
        old=AcquiredStarterOwner(*args,card)
        with self.assertRaises(ValueError):NativeHealOwner(*args,card,card)
        new=NativeHealOwner(*args,card,damage)
        s,fl,sha,bag=old.recover_joint()
        self.assertEqual((s.generation,sha,bag.shared),(34,R137,POTION))
        with self.assertRaises(ValueError):new.register_damage(old,snap('saved.bin'),snap('stable.bin'))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_damage(old,snap('damaged.bin'),snap('damaged-stable.bin'))
        self.assertEqual(path.read_bytes(),initial)
        self.assertEqual(new.register_damage(old,snap('damaged.bin'),snap('damaged-stable.bin')),'3171d684d9771bc1181ceaa497895564803463e99f56083eb0c6f2de66d4fe59')
        ds,df,_,db=new.recover_joint();self.assertEqual((ds.generation,db.shared),(35,POTION))
        self.assertEqual(next(x for x in ds.entries if x.identity==STARTER_UID).revision,1)
        self.assertEqual((df[RR],df[GG]),(fl[RR],fl[GG]))
        damaged_checkpoint=path.read_bytes()
        altered=bytearray(snap('cold/cold.bin'));altered[-1]^=1
        with self.assertRaises(ValueError):new.register_heal(snap('saved.bin'),snap('stable.bin'),bytes(altered))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_heal(snap('saved.bin'),snap('stable.bin'),snap('cold/cold.bin'))
        self.assertEqual(path.read_bytes(),damaged_checkpoint)
        self.assertEqual(new.register_heal(snap('saved.bin'),snap('stable.bin'),snap('cold/cold.bin')),'676115d74a12a808197735125c6be915da64022b9d1ffe78abb90a4873176171')
        end,ef,_,eb=new.recover_joint()
        self.assertEqual((end.generation,end.active,eb.shared,eb.buckets),(36,HNS,(),bag.buckets))
        self.assertEqual(tuple(x for x in end.entries if x.identity!=STARTER_UID),tuple(x for x in s.entries if x.identity!=STARTER_UID))
        final=next(x for x in end.entries if x.identity==STARTER_UID)
        self.assertEqual((final.revision,final.canonical),(2,card))
        self.assertEqual((ef[RR],ef[GG]),(fl[RR],fl[GG]))
        for world in (RR,GG):
            with self.assertRaises(ValueError):make(world,end.generation,end.boxes,end.entries,new.bindings,end.caches)
        with self.assertRaises(ValueError):new.register_heal(snap('saved.bin'),snap('stable.bin'),snap('cold/cold.bin'))
        self.assertEqual(prior.read_bytes(),initial)

if __name__=='__main__':unittest.main()
