"""Pure synthetic single-owner journal protocol; no filesystem or native data."""
import json
import unittest
from dataclasses import replace

import xgba_slot_budget as sb
import xgba_visibility_journal as j
import xgba_seven_native_bag as seven
from regional_bag import RegionalLedger

GREAT=('item:GREAT_BALL','single-use',1)
BALL=('item:POKE_BALL','single-use',1)
ULTRA=('item:ULTRA_BALL','single-use',1)
BINDING='d'*64

def pockets(world,**occupied):
    return tuple((name,tuple(occupied.get(name,()))+((0,0),)*(count-len(occupied.get(name,()))))
                 for name,count in sb.geometry(world))

class JournalProtocol(unittest.TestCase):
    def setUp(self):
        self.local=tuple((500+i,1+i%3) for i in range(49))
        rr=pockets('radical-red',balls=self.local)
        _,local=sb._partition('radical-red',rr)
        ledger=RegionalLedger(tuple(sorted((GREAT,BALL))),tuple(sorted(
          (w,local if w=='radical-red' else ()) for w in seven.PROFILES)),'radical-red',7)
        plan=sb.plan(ledger,rr)
        self.mirrors=tuple(j.mirror(w,3,'synthetic-first-'+w) for w in sorted(seven.PROFILES))
        active=next(m for m in self.mirrors if m.world=='radical-red')
        self.decoded={(m.world,m.native_sha):pockets(m.world) for m in self.mirrors}
        self.decoded[(active.world,active.native_sha)]=plan.candidate
        rec=sb.confirm(ledger,plan,plan.candidate,native_generation=3,native_sha=active.native_sha,
                       donor_sha=active.donor_sha,runtime_sha=active.runtime_sha)
        self.initial=j.initial(ledger,rec,self.mirrors,binding_sha=BINDING,owner_token='synthetic-PC-v7',
                               decoded=self.decoded)
        self.oldsha=j.digest(self.initial)

    def read(self,raw):return j.read(raw,binding_sha=BINDING,decoded=self.decoded)
    def save(self):
        after=j.mirror('radical-red',4,'synthetic-RR-next')
        self.decoded[(after.world,after.native_sha)]=pockets('radical-red',balls=(*self.local[:-1],(2,1)))
        return j.save_candidate(self.initial,expected_sha=self.oldsha,binding_sha=BINDING,
                    decoded=self.decoded,after=after,owner_token='synthetic-PC-v8')

    def test_single_envelope_binds_owner_visibility_and_all_seven_mirror_pins(self):
        owner=self.read(self.initial)
        self.assertEqual(owner.ledger.generation,7)
        self.assertEqual(owner.visibility.visible,(GREAT,))
        self.assertEqual(owner.visibility.escrow,(BALL,))
        self.assertEqual(owner.mirrors,self.mirrors)
        self.assertEqual(j.encode(owner,self.decoded),self.initial)

    def test_before_and_after_atomic_replace_restart_old_or_new_only(self):
        candidate=self.save();newsha=j.digest(candidate)
        for phase in ('before-pending-sync','after-pending-sync','after-replace',None):
            with self.subTest(phase=phase):
                image,status=j.publish(j.Journal(self.initial),candidate,expected_sha=self.oldsha,
                        binding_sha=BINDING,decoded=self.decoded,interrupt=phase)
                expected=7 if phase in ('before-pending-sync','after-pending-sync') else 8
                got=j.recover(image,trusted_current_shas=(self.oldsha,newsha),binding_sha=BINDING,
                              decoded=self.decoded)
                self.assertEqual(got.ledger.generation,expected)
                self.assertEqual(got.visibility.escrow,(BALL,))
                if expected==7:
                    self.assertEqual(got.visibility.visible,(GREAT,))
                else:self.assertEqual(got.visibility.visible,(ULTRA,))
                if phase=='after-replace':self.assertEqual(status,'directory-durability-uncertain')
        # The directory durability ambiguity may expose either previous or
        # replacement file; only independently trusted current hashes allowed.
        self.assertEqual(j.recover(j.Journal(self.initial,candidate),
             trusted_current_shas=(self.oldsha,newsha),binding_sha=BINDING,decoded=self.decoded).ledger.generation,7)

    def test_pending_never_promoted_corrupt_missing_or_untrusted_current(self):
        candidate=self.save();newsha=j.digest(candidate)
        for current in (None,b'corrupt',self.initial):
            with self.subTest(current=current),self.assertRaises(ValueError):
                j.recover(j.Journal(current,candidate),trusted_current_shas=(newsha,),
                          binding_sha=BINDING,decoded=self.decoded)
        # Even a corrupt pending record is not used to replace a valid current.
        owner=j.recover(j.Journal(self.initial,b'broken-pending'),
                        trusted_current_shas=(self.oldsha,),binding_sha=BINDING,decoded=self.decoded)
        self.assertEqual(owner.ledger.generation,7)

    def test_valid_travel_reprojects_escrow_and_preserves_all_dormant_mirrors(self):
        saved=self.save();old=self.read(saved);sha=j.digest(saved)
        target=next(m for m in old.mirrors if m.world=='emerald')
        ledger=replace(old.ledger,active='emerald',generation=old.ledger.generation+1)
        proposal=sb.plan(ledger,self.decoded[(target.world,target.native_sha)])
        after=j.mirror('emerald',target.native_generation,'synthetic-EE-projected')
        self.decoded[(after.world,after.native_sha)]=proposal.candidate
        candidate=j.travel_candidate(saved,expected_sha=sha,binding_sha=BINDING,decoded=self.decoded,
                   after=after,owner_token='synthetic-PC-travel-v9')
        image,_=j.publish(j.Journal(saved),candidate,expected_sha=sha,binding_sha=BINDING,decoded=self.decoded)
        owner=j.recover(image,trusted_current_shas=(j.digest(candidate),),binding_sha=BINDING,decoded=self.decoded)
        self.assertEqual(owner.ledger.active,'emerald')
        self.assertEqual(owner.ledger.shared,old.ledger.shared)
        self.assertEqual(owner.visibility.visible,old.ledger.shared)
        self.assertEqual(owner.visibility.escrow,())
        self.assertEqual(tuple(m for m in owner.mirrors if m.world!='emerald'),
                         tuple(m for m in old.mirrors if m.world!='emerald'))
        self.assertEqual(owner.ledger.buckets,old.ledger.buckets)

    def test_stale_cas_duplicate_replay_wrong_mirror_or_owner_registry(self):
        saved=self.save();newsha=j.digest(saved)
        with self.assertRaisesRegex(ValueError,'Stale'):
            j.publish(j.Journal(saved),saved,expected_sha=self.oldsha,binding_sha=BINDING,decoded=self.decoded)
        with self.assertRaisesRegex(ValueError,'Candidate parent'):
            j.publish(j.Journal(saved),saved,expected_sha=newsha,binding_sha=BINDING,decoded=self.decoded)
        good=self.read(saved)
        dormant=j.mirror('ghost-grey',3,'synthetic-unapproved-dormant-change')
        forged=replace(good,mirrors=tuple(dormant if m.world=='ghost-grey' else m for m in good.mirrors))
        forged_raw=j.encode(forged,self.decoded)
        with self.assertRaisesRegex(ValueError,'exact reviewed'):
            j.publish(j.Journal(self.initial),forged_raw,expected_sha=self.oldsha,binding_sha=BINDING,decoded=self.decoded)
        with self.assertRaisesRegex(ValueError,'Wrong owner binding'):
            j.read(saved,binding_sha='e'*64,decoded=self.decoded)

    def test_same_sku_collision_and_missing_independent_readback_refused(self):
        after=j.mirror('radical-red',4,'synthetic-overlap')
        self.decoded[(after.world,after.native_sha)]=pockets('radical-red',balls=(*self.local[:-1],(3,1),(4,1)))
        with self.assertRaisesRegex(ValueError,'Same-SKU'):
            j.save_candidate(self.initial,expected_sha=self.oldsha,binding_sha=BINDING,
                    decoded=self.decoded,after=after,owner_token='synthetic-no')
        with self.assertRaisesRegex(ValueError,'Missing independent'):
            j.read(self.initial,binding_sha=BINDING,decoded={})

    def test_wrong_schema_checksum_and_duplicate_fields_do_not_recover(self):
        doc=json.loads(self.initial)
        doc['payload']['schema']='old-owner-schema'
        doc['sha256']=j.digest(j.stable(doc['payload']))
        with self.assertRaisesRegex(ValueError,'schema'):
            self.read(j.stable(doc))
        doc=json.loads(self.initial);doc['payload']['owner_token']='corrupt'
        with self.assertRaisesRegex(ValueError,'checksum'):
            self.read(j.stable(doc))
        dup=self.initial[:-1]+b',"sha256":"duplicate"}'
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            self.read(dup)


if __name__=='__main__':
    unittest.main()
