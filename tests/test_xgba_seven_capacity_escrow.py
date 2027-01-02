"""Pure source-policy tests for the seven-native planner.

The adapter boundary is mocked with decoded synthetic tuples. No ROM,
Flash, emulator, native fixture, or actual candidate bytes are loaded/written.
"""
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from regional_bag import RegionalLedger, project, project_pocket
from xgba_general_ee_inventory import _project_slots
import xgba_seven_native_bag as seven

POTION="item:POTION"
BALL="item:POKE_BALL"
GIGA="tm:GIGA_DRAIN"

def sku(semantic, qty, policy="single-use"):
    return semantic,policy,qty

def owner(world, stock, local=()):
    buckets=tuple(sorted((w,local if w==world else ()) for w in seven.PROFILES))
    return RegionalLedger(tuple(sorted(stock)),buckets,world,10)

def observed(generation, shared, local=()):
    return generation,(),(),b'decoded-storage',tuple(sorted(shared)),local


class CapacityEscrow(unittest.TestCase):
    def project(self, world, stock, local=()):
        state=owner(world,stock,local)
        profile=seven._visible_profile(world,local,state.shared)
        result,retained=project(state,profile)
        self.assertEqual(retained,local)
        self.assertEqual(result.ledger,state.shared)
        return result

    def call_stage(self, world, state, selected, escrow):
        local=dict(state.buckets)[world]
        before=observed(3,(),local)
        after=observed(3,selected,local)
        base=seven.ADAPTERS[world]
        def write(_donor,_raw,native_only,**_kwargs):
            if world in ('radical-red','heart-soul'):
                projected,_=project(native_only,base.profile)
                # Exercise the actual shared-stack contract at the mock
                # boundary; no native candidate is written or loaded.
                ids=set(base.profile.native)
                project_pocket(((0,0),)*len(ids),ids,projected.native,compact_shared=True)
            return b'synthetic-candidate'
        writer=Mock(side_effect=write)
        adapter=replace(base,rewrite=writer)
        with patch.dict(seven.ADAPTERS,{world:adapter}), \
             patch.object(seven,'capture',side_effect=[before,after]):
            result,visible,hidden=seven.stage(world,b'',b'',b'synthetic-input',state,
                expected_sha=seven.digest(b'synthetic-input'),expected_generation=3)
        self.assertEqual((result,visible,hidden),(b'synthetic-candidate',selected,escrow))
        self.assertEqual(writer.call_args.args[2].shared,selected)
        self.assertEqual(writer.call_args.args[2].buckets,state.buckets)
        self.assertEqual(state.shared,tuple(sorted((*selected,*escrow))))

    def settle(self, state, before, after, local=()):
        with patch.object(seven,'capture',side_effect=[observed(7,before,local),
                                                       observed(8,after,local)]):
            return seven.after_native_save(state,b'',b'',b'prior',b'new',
                expected_generation=10,expected_sha=seven.digest(b'prior'))

    def test_compact_writer_boundary_99_100_all_five(self):
        cases=(('heart-soul',POTION,28),('ghost-grey',BALL,4),
               ('radical-red',POTION,13),('firered',POTION,13),
               ('unbound',POTION,13))
        for world,semantic,item in cases:
            with self.subTest(world=world):
                self.assertEqual(self.project(world,(sku(semantic,99),)).native,((item,99),))
                result=self.project(world,(sku(semantic,100),))
                self.assertEqual(result.native,())
                self.assertEqual(result.escrow,(sku(semantic,100),))
                # Exact old common writer actually refuses 100, not a guessed
                # capacity from an unrelated native game or source catalogue.
                with self.assertRaises(ValueError):
                    project_pocket(((0,0),),{item},((item,100),))

    def test_odyssey_reusable_case_and_quantity_gate_are_independent(self):
        case=(('keys',364,1),)
        self.assertEqual(self.project('odyssey',(sku(GIGA,1,'reusable'),),case).native,((307,1),))
        for qty,local in ((1,()),(2,case)):
            result=self.project('odyssey',(sku(GIGA,qty,'reusable'),),local)
            self.assertEqual(result.native,())
            self.assertEqual(result.escrow,(sku(GIGA,qty,'reusable'),))

    def test_ee_999_1000_and_physical_upper_bound(self):
        for qty in (999,1000):
            result=self.project('emerald',(sku(POTION,qty),))
            self.assertEqual(result.native,((28,qty),))
            self.assertEqual(result.escrow,())
        self.assertEqual(_project_slots(((0,0),(0,0)),{28},((28,1000),),True),
                         ((28,999),(28,1)))
        with self.assertRaisesRegex(ValueError,"capacity"):
            _project_slots(((0,0),),{28},((28,1000),),True)
        self.assertEqual(self.project('emerald',(sku(BALL,15984),)).native,((1,15984),))
        self.assertEqual(self.project('emerald',(sku(BALL,15985),)).escrow,(sku(BALL,15985),))

    def test_real_planner_escrows_whole_sku_and_restores_in_supported_world(self):
        ledger=owner('radical-red',(sku(BALL,3),sku(POTION,120)))
        self.call_stage('radical-red',ledger,(sku(BALL,3),),(sku(POTION,120),))
        # Ordinary observed use of one visible ball changes only that SKU.
        settled=self.settle(ledger,(sku(BALL,3),),(sku(BALL,2),))
        self.assertEqual(settled.shared,(sku(BALL,2),sku(POTION,120)))
        ee=owner('emerald',settled.shared)
        self.call_stage('emerald',ee,ee.shared,())

    def test_existing_large_native_stack_visible_during_reconciliation(self):
        for qty in (100,999):
            ledger=owner('heart-soul',(sku(POTION,qty),))
            # Prior authenticated native capture already has exact qty. Its
            # native use is accounted; it is not newly projected or truncated.
            updated=self.settle(ledger,(sku(POTION,qty),),(sku(POTION,qty-1),))
            self.assertEqual(updated.shared,(sku(POTION,qty-1),))
        incoming=owner('heart-soul',(sku(POTION,999),))
        self.call_stage('heart-soul',incoming,(),incoming.shared)

    def test_same_sku_acquisition_while_escrowed_refused(self):
        ledger=owner('firered',(sku(POTION,120),))
        original=ledger.shared
        with self.assertRaisesRegex(ValueError,"active bag/escrow ambiguity"):
            self.settle(ledger,(),(sku(POTION,1),))
        self.assertEqual(ledger.shared,original)


if __name__=='__main__':
    unittest.main()
