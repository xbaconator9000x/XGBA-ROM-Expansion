import json,os,sys,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_rr_held_xp_live import *
from xgba_rr_held_xp_battle import accept
RECEIPT=Path(__file__).resolve().parents[1]/'semantic-snapshots/curated/xgba_rr_active_held_xp_battle_proof.json'
INPUTS=('XGBA_RADICAL_RED_DONOR','XGBA_GHOST_GREY_DONOR','XGBA_HELD_XP_CORE','XGBA_RR_HELD_XP_SEED_ZIP')
class ActiveHeldXp(unittest.TestCase):
    def test_reference_scope_and_binding(self):
        from xgba_held_xp_effect import ACTIVE_NATIVE_PERCENT
        self.assertEqual(EFFECTS[RR_ID].percent,150) # dormant stock arithmetic proof
        self.assertEqual(ACTIVE_NATIVE_PERCENT[RR_ID],250)
        self.assertEqual(select_effect(source_receipt(RR_ID),RR_ID)['percent'],250)
        self.assertEqual(select_effect(source_receipt(GG_ID),RR_ID)['percent'],200)
        self.assertIsNone(select_effect(source_receipt(GG_ID),RR_ID)['native_slot'])
        with self.assertRaises(ValueError):materialize(b'bad',b'bad')
        with self.assertRaises(ValueError):fixture(b'bad',b'bad',375)
    def test_native_receipt(self):
        d=json.loads(RECEIPT.read_bytes());rows=d['rows']
        self.assertEqual([r['native_xp_gain'] for r in rows],[61,152,122])
        self.assertEqual([r['after']['held'] for r in rows],[0,197,375])
        self.assertEqual([r['after']['xp'] for r in rows],[195,286,256])
        self.assertEqual({r['candidate_sha256'] for r in rows},{d['binding']['candidate_sha256']})
        self.assertEqual({(r['opponent']['pid'],r['opponent']['species'],r['opponent']['level']) for r in rows},{(745341,7,5)})
        self.assertTrue(all(r['native_normal_save_generation']==2 and r['prior_flash_bank_unchanged'] and r['independent_cold_continue'] and r['cold_party']==r['after'] for r in rows))
        self.assertTrue(all(not r['automatic_tardis_transfer'] for r in rows))
        self.assertFalse(d['automatic_tardis_transfer'])
        self.assertFalse(d['native_stock_150_percent_routine_active'])
        self.assertTrue(d['private_fixture_held_and_thunderbolt_seeded'])
    @unittest.skipUnless(os.getenv(INPUTS[0]) and os.getenv(INPUTS[1]) and os.getenv(INPUTS[3]),'exact private owner originals and starter seed required')
    def test_exact_recipe_and_fixture(self):
        rr=Path(os.environ[INPUTS[0]]).read_bytes();gg=Path(os.environ[INPUTS[1]]).read_bytes()
        candidate,binding=materialize(rr,gg)
        d=json.loads(RECEIPT.read_bytes())
        self.assertEqual(binding,d['binding'])
        self.assertEqual(candidate[XP_BRANCH:XP_EXIT],rr[XP_BRANCH:XP_EXIT])
        self.assertEqual(candidate[0x1094990:0x1094994],rr[0x1094990:0x1094994])
        with zipfile.ZipFile(os.environ[INPUTS[3]]) as z: seed=z.read('repro.sav')
        self.assertEqual([digest(fixture(rr,seed,h)) for h in (0,197,375)],[r['fixture_sha256'] for r in d['rows']])
    @unittest.skipUnless(all(os.getenv(x) for x in INPUTS),'optional exact native replay requires private originals, seed and core')
    def test_exact_native_battle_replay(self):
        rr=Path(os.environ[INPUTS[0]]).read_bytes();gg=Path(os.environ[INPUTS[1]]).read_bytes()
        with zipfile.ZipFile(os.environ[INPUTS[3]]) as z:seed=z.read('repro.sav')
        actual=accept(os.environ[INPUTS[2]],rr,gg,seed)
        expected=json.loads(RECEIPT.read_bytes())
        # RTC/playtime can affect normal save and LCD timestamp fields even
        # with identical inputs; compare the actual native semantic evidence.
        self.assertEqual(actual['binding'],expected['binding'])
        for a,b in zip(actual['rows'],expected['rows']):
            for k in ('fixture_sha256','candidate_sha256','initial','opponent','after','native_xp_gain',
                      'native_normal_save_generation','prior_flash_bank_unchanged','independent_cold_continue','cold_party'):
                self.assertEqual(a[k],b[k])
if __name__=='__main__':unittest.main()
