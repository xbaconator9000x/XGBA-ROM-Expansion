"""Pure slot-budget design tests on synthetic decoded rows only."""
import unittest
from dataclasses import replace

import xgba_slot_budget as sb
import xgba_seven_native_bag as seven
from regional_bag import RegionalLedger,project,project_pocket
from xgba_general_ee_inventory import _project_slots

GREAT=('item:GREAT_BALL','single-use',1)
BALL=('item:POKE_BALL','single-use',1)
POTION=('item:POTION','single-use',1000)
ANTIDOTE=('item:ANTIDOTE','single-use',1)
ULTRA=('item:ULTRA_BALL','single-use',1)

def pockets(world,**occupied):
    return tuple((name,tuple(occupied.get(name,()))+((0,0),)*(count-len(occupied.get(name,()))))
                 for name,count in sb.geometry(world))

def ledger(world,shared,physical):
    _,local=sb._partition(world,physical)
    return RegionalLedger(tuple(sorted(shared)),tuple(sorted(
        (w,local if w==world else ()) for w in seven.PROFILES)),world,7)

def identity(world):
    c=seven.PROFILES[world]
    return dict(donor_sha=c.donor_sha,runtime_sha=c.runtime_sha)

class SlotBudget(unittest.TestCase):
    def test_exact_all_seven_decoded_geometry_and_routes(self):
        expected={
            'heart-soul':{'ordinary':236,'items':92,'balls':39,'machines':160,'berries':66,'key':60},
            'ghost-grey':{'items':42,'key':30,'balls':13,'machines':58,'berries':43},
            'radical-red':{'items':450,'keys':75,'balls':50,'machines':128,'berries':75},
            'firered':{'items':42,'balls':13,'machines':58,'berries':43,'keys':30},
            'emerald':{'items':30,'keys':30,'balls':16,'machines':64,'berries':46},
            'unbound':{'items':450,'keys':75,'balls':50,'machines':128,'berries':75},
            'odyssey':{'items':400,'keys':60,'balls':28,'machines':128,'berries':67},
        }
        for world,shape in expected.items():
            with self.subTest(world=world):
                self.assertEqual(dict(sb.geometry(world)),shape)
                physical=pockets(world)
                l=ledger(world,(),physical)
                self.assertEqual(sb.plan(l,physical).candidate,physical)
                self.assertEqual(set(sb.routes(world)),{r.item_id for r in seven.ADAPTERS[world].profile.rules if not r.local})
                first,rows=physical[0]
                with self.assertRaisesRegex(ValueError,"capacity"):
                    sb.plan(l,((first,rows[:-1]),*physical[1:]))
                with self.assertRaisesRegex(ValueError,"Incomplete"):
                    sb.plan(l,physical[1:])

    def full_rr(self):
        # Synthetic ID rows, not a claim that these are actual game ball IDs.
        # Exact physical row count and pure writer behaviour are the evidence.
        local=tuple((500+i,1+i%3) for i in range(49))
        physical=pockets('radical-red',balls=local)
        l=ledger('radical-red',(GREAT,BALL),physical)
        return l,physical,local

    def test_mixed_sku_actual_compact_writer_failure_and_deterministic_escrow(self):
        l,physical,local=self.full_rr()
        compat=seven._visible_profile(l.active,dict(l.buckets)[l.active],l.shared)
        projected,_=project(l,compat)
        self.assertEqual(projected.native,((3,1),(4,1)))
        with self.assertRaisesRegex(ValueError,"Native pocket capacity"):
            project_pocket(dict(physical)['balls'],{1,2,3,4},projected.native,compact_shared=True)
        p=sb.plan(l,physical)
        self.assertEqual(p.visible,(GREAT,));self.assertEqual(p.escrow,(BALL,))
        self.assertEqual(dict(p.candidate)['balls'],(*local,(3,1)))
        self.assertEqual(sb.plan(l,dict(reversed(physical))),p)
        self.assertEqual(l.shared,tuple(sorted((GREAT,BALL))))

    def test_ee_exact_repeated_local_slots_and_multi_stack_capacity(self):
        # 29 independent physical fossil rows, one aggregated regional ID.
        # These are synthetic decoded rows, not native acquisition evidence.
        local=tuple((165,1) for _ in range(29))
        physical=pockets('emerald',items=local)
        l=ledger('emerald',(POTION,ANTIDOTE),physical)
        self.assertEqual(dict(l.buckets)['emerald'],(('items',165,29),))
        ids=seven.ADAPTERS['emerald'].profile.shared
        antidote=ids[ANTIDOTE[:2]].item_id
        with self.assertRaisesRegex(ValueError,"Native EE pocket capacity"):
            _project_slots(dict(physical)['items'],{28,antidote},((28,1000),(antidote,1)),True)
        p=sb.plan(l,physical)
        self.assertEqual(p.visible,(ANTIDOTE,));self.assertEqual(p.escrow,(POTION,))
        self.assertEqual(dict(p.candidate)['items'],(*local,(antidote,1)))
        self.assertEqual(_project_slots(((0,0),(0,0)),{28},((28,1000),),True),((28,999),(28,1)))

    def test_ee_existing_fragmented_stacks_use_exact_writer_not_optimistic_count(self):
        local=tuple((165,1) for _ in range(27))
        physical=pockets('emerald',items=(*local,(28,1),(28,1),(28,1)))
        l=ledger('emerald',(POTION,ANTIDOTE),physical)
        antidote=seven.ADAPTERS['emerald'].profile.shared[ANTIDOTE[:2]].item_id
        # The old writer retains existing fragmented stacks before filling.
        # 2 minimum Potion slots + 1 Antidote would look like a fit on paper.
        with self.assertRaisesRegex(ValueError,"Native EE pocket capacity"):
            _project_slots(dict(physical)['items'],{28,antidote},((28,1000),(antidote,1)),True)
        p=sb.plan(l,physical)
        self.assertEqual(p.visible,(ANTIDOTE,));self.assertEqual(p.escrow,(POTION,))
        self.assertEqual(dict(p.candidate)['items'][:27],local)

    def receipt(self):
        l,physical,local=self.full_rr()
        p=sb.plan(l,physical)
        r=sb.confirm(l,p,p.candidate,native_generation=3,native_sha='a'*64,**identity(l.active))
        return l,p,r,local

    def test_persisted_receipt_retains_escrow_after_pickup_toss_and_free_slots(self):
        l,p,r,local=self.receipt()
        # Toss one local row and consume native Great Ball. Pick up distinct
        # Ultra Ball. Do not manufacture previously escrowed Poké Ball.
        after=pockets(l.active,balls=(*local[:-1],(2,1)))
        updated,r2=sb.settle(l,r,p.candidate,after,prior_generation=3,prior_sha='a'*64,
             after_generation=4,after_sha='b'*64,**identity(l.active))
        self.assertEqual(updated.shared,tuple(sorted((BALL,ULTRA))))
        self.assertEqual(r2.visible,(ULTRA,));self.assertEqual(r2.escrow,(BALL,))
        # Dynamic capacity now could admit Poké Ball, but the actual native
        # slot receipt is authoritative for local play until a new projection.
        self.assertEqual(sb.plan(updated,after).escrow,())
        after2=pockets(l.active,balls=local[:-1])
        u3,r3=sb.settle(updated,r2,after,after2,prior_generation=4,prior_sha='b'*64,
             after_generation=5,after_sha='c'*64,**identity(l.active))
        self.assertEqual(u3.shared,(BALL,));self.assertEqual(r3.escrow,(BALL,))
        self.assertEqual(r3.visible,())

    def test_same_sku_acquisition_while_escrowed_refused(self):
        l,p,r,local=self.receipt()
        after=pockets(l.active,balls=(*local[:-1],(3,1),(4,1)))
        with self.assertRaisesRegex(ValueError,"Same-SKU"):
            sb.settle(l,r,p.candidate,after,prior_generation=3,prior_sha='a'*64,
                after_generation=4,after_sha='b'*64,**identity(l.active))
        self.assertEqual(l.shared,tuple(sorted((GREAT,BALL))))

    def test_wrong_stale_or_forged_receipts_and_readback_refused(self):
        l,p,r,local=self.receipt()
        good=dict(prior_generation=3,prior_sha='a'*64,after_generation=4,after_sha='b'*64,**identity(l.active))
        changes=(
            replace(r,schema='v0'),replace(r,world='firered'),replace(r,owner_generation=6),
            replace(r,ledger_sha='0'*64),replace(r,runtime_sha='0'*64),
            replace(r,donor_sha='0'*64),replace(r,native_generation=2),
            replace(r,native_sha='0'*64),replace(r,pockets_sha='0'*64),
            replace(r,visible=(BALL,),escrow=(GREAT,)),
            replace(r,visible=(),escrow=(BALL,)),
        )
        for invalid in changes:
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                sb.settle(l,invalid,p.candidate,p.candidate,**good)
        for extra in ({'after_generation':3},{'prior_sha':'0'*64},{'after_sha':'a'*64},{'donor_sha':'0'*64},{'runtime_sha':'0'*64}):
            with self.subTest(extra=extra),self.assertRaises(ValueError):
                sb.settle(l,r,p.candidate,p.candidate,**{**good,**extra})
        with self.assertRaisesRegex(ValueError,"readback differs"):
            sb.confirm(l,p,pockets(l.active,balls=local),native_generation=3,native_sha='a'*64,**identity(l.active))
        with self.assertRaisesRegex(ValueError,"forged"):
            sb.confirm(l,replace(p,visible=()),p.candidate,native_generation=3,native_sha='a'*64,**identity(l.active))


if __name__=='__main__':
    unittest.main()
