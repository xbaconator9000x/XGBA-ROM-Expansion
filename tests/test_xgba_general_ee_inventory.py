"""Pure deterministic rejection/compaction checks and opt-in exact native fixtures."""
import os,struct,unittest
from pathlib import Path
import xgba_general_ee_inventory as e
from regional_bag import RegionalLedger
from xgba_tardis_machine_bag import _ledger_rows
from xgba_shared_pc_ledger import Binding,Revision,View,Owned,Position,uid

class TestSlots(unittest.TestCase):
    def test_native_split_and_local_custody(self):
        old=((168,1),(168,2),(28,5),(0,0),(0,0))
        r=e._project_slots(old,{28},((28,1001),),False)
        self.assertEqual(r,((168,1),(168,2),(28,999),(28,2),(0,0)))
        self.assertEqual(e._project_slots(r,{28},((28,1001),),False),r)
    def test_split_capacity_refusal(self):
        with self.assertRaisesRegex(ValueError,'capacity'):
            e._project_slots(((168,1),(0,0)),{28},((28,1000),),False)
    def test_compaction_requires_explicit_permission(self):
        old=((28,1),(168,2),(0,0))
        with self.assertRaisesRegex(ValueError,'hole'):
            e._project_slots(old,{28},(),False)
        self.assertEqual(e._project_slots(old,{28},(),True),((168,2),(0,0),(0,0)))
    def test_unreviewed_local_cannot_be_projected(self):
        with self.assertRaisesRegex(ValueError,'Invalid shared'):
            e._project_slots(((168,1),(0,0)),{28},((168,2),),True)
    def test_existing_native_sparse_noop(self):
        old=((168,1),(0,0),(168,2))
        self.assertEqual(e._project_slots(old,{28},(),False),old)
    def test_no_stacked_key_grant(self):
        self.assertNotIn(709,{r.item_id for r in e._profile().shared.values()})
        self.assertTrue(e._profile().native[709].local)
        self.assertTrue(e._profile().native[682].local)

@unittest.skipUnless(os.environ.get('XGBA_EE_NATIVE_ROM') and os.environ.get('XGBA_EE_NATIVE_SAVE'),'authorized exact native private fixtures absent')
class TestExactNative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom=Path(os.environ['XGBA_EE_NATIVE_ROM']).read_bytes()
        cls.raw=Path(os.environ['XGBA_EE_NATIVE_SAVE']).read_bytes()
        cls.n=e.read_ee(cls.rom,cls.raw)
    def auth(self):return dict(expected_sha=self.n.sha,expected_generation=self.n.generation)
    def ledger(self,shared=(),local=None):
        return RegionalLedger(_ledger_rows(dict(shared)),(('emerald',self.n.local if local is None else local),),'emerald',0)
    def test_exact_read(self):
        self.assertEqual(len(self.n.storage),34144)
        self.assertEqual(len(self.n.pockets),5)
        self.assertEqual(e.capture(self.rom,self.raw),(self.n.shared,self.n.local))
    def test_reject_wrong_rom(self):
        r=bytearray(self.rom);r[0]^=1
        with self.assertRaisesRegex(ValueError,'Wrong exact'):e.read_ee(r,self.raw)
    def test_reject_stale_full_hash(self):
        with self.assertRaisesRegex(ValueError,'Stale'):
            e.rewrite_bag(self.rom,self.raw,self.ledger(),expected_sha='0'*64,expected_generation=self.n.generation)
    def test_reject_stale_generation(self):
        with self.assertRaisesRegex(ValueError,'Stale'):
            e.rewrite_bag(self.rom,self.raw,self.ledger(),expected_sha=self.n.sha,expected_generation=self.n.generation+1)
    def test_wrong_active_owner_refused(self):
        from dataclasses import replace
        with self.assertRaisesRegex(ValueError,'destination owner'):
            e.rewrite_bag(self.rom,self.raw,replace(self.ledger(),active='firered'),**self.auth())
    def test_local_progression_key_injection_refused(self):
        with self.assertRaisesRegex(ValueError,'custody'):
            e.rewrite_bag(self.rom,self.raw,self.ledger(local=(('keys',709,1),)),**self.auth())
    def test_bag_projection_and_policy_escrow(self):
        desired=((('item:POTION','single-use'),1001),(('tm:FLAMETHROWER','single-use'),2),(('tm:FLAMETHROWER','reusable'),1))
        out=e.rewrite_bag(self.rom,self.raw,self.ledger(desired),**self.auth())
        n=e.read_ee(self.rom,out)
        self.assertEqual(n.party,self.n.party);self.assertEqual(n.storage,self.n.storage);self.assertEqual(n.local,self.n.local)
        self.assertEqual([q for i,q in dict(n.pockets)['items'] if i==28],[999,2])
        self.assertIn(('tm:FLAMETHROWER','single-use',2),n.shared)
        self.assertNotIn(('tm:FLAMETHROWER','reusable',1),n.shared)
    def test_unregistered_native_card_preserved(self):
        if not self.n.party:self.skipTest('empty native seed')
        self.assertEqual(e.rewrite_pc(self.rom,self.raw,(),(),**self.auth()),self.raw)
    def test_unreviewed_owner_binding_refused(self):
        if not self.n.party:self.skipTest('empty native seed')
        with self.assertRaisesRegex(ValueError,'Unregistered'):
            e.rewrite_pc(self.rom,self.raw,(Owned(uid(self.n.party[0]),0,Position('party',0)),),(),**self.auth())
    def test_native_branch_corruption_refused(self):
        r=bytearray(self.raw);r[self.n.pc.sections[1]+0x560]^=1
        with self.assertRaises(ValueError):e.read_ee(self.rom,r)

if __name__=='__main__':unittest.main()
