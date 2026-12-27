import copy,json,os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_held_xp_effect import (EFFECTS,GG_ID,RR_ID,DIAG_ALIAS,ITEM_SLOT,source_receipt,
    select_effect,validate_rom,foreign_alias,run_probe,digest,PROFILES,XP_BRANCH,XP_EXIT)
from xgba_item_compatibility import FR_ID,Index
RECEIPT=Path(__file__).resolve().parents[1]/'semantic-snapshots/curated/xgba_held_xp_effect_proof.json'
INPUTS=('XGBA_GHOST_GREY_DONOR','XGBA_RADICAL_RED_DONOR','XGBA_HELD_XP_CORE')
class HeldXp(unittest.TestCase):
    def test_exact_receipts_distinct(self):
        ghost,rr=source_receipt(GG_ID),source_receipt(RR_ID)
        self.assertNotEqual(ghost['identity'],rr['identity'])
        self.assertNotEqual(ghost['native_record_sha256'],rr['native_record_sha256'])
        self.assertEqual((ghost['hold_effect_native'],ghost['hold_parameter_native']),(rr['hold_effect_native'],rr['hold_parameter_native']))
        self.assertEqual((EFFECTS[GG_ID].percent,EFFECTS[RR_ID].percent),(200,150))
        self.assertEqual(Index().match(GG_ID,197,RR_ID)['status'],'origin-custody')
    def test_fail_closed_binding(self):
        g=source_receipt(GG_ID);r=source_receipt(RR_ID)
        self.assertEqual(select_effect(g,GG_ID)['native_slot'],197)
        self.assertEqual(select_effect(r,RR_ID)['native_slot'],197)
        f=select_effect(g,RR_ID)
        self.assertEqual((f['status'],f['native_slot'],f['diagnostic_alias_slot'],f['percent']),('foreign-handler-required',None,375,200))
        self.assertEqual(select_effect(r,GG_ID)['status'],'escrow')
        self.assertEqual(select_effect(g,FR_ID)['status'],'escrow')
        for key,value in [('source_native_slot',198),('source_donor_sha256','0'*64),('hold_effect_native',39),
                           ('hold_parameter_native',1),('native_record_sha256','0'*64),('identity',r['identity']),
                           ('acquired_policy','reusable')]:
            with self.assertRaises(ValueError):select_effect({**g,key:value},RR_ID)
        with self.assertRaises(ValueError):select_effect(g,'fake')
        with self.assertRaises(ValueError):validate_rom(b'bad',GG_ID)
        with self.assertRaises(ValueError):foreign_alias(b'bad',b'bad')
    def test_committed_native_receipt(self):
        j=json.loads(RECEIPT.read_bytes());self.assertEqual(len(j['rows']),14)
        self.assertFalse(j['runtime_enabled'])
        self.assertTrue(all(not r['native_save_written'] and r['read_method']=='native-ewram-map' for r in j['rows']))
        f=[r for r in j['rows'] if r['foreign_candidate']]
        self.assertEqual(len({r['candidate_sha256'] for r in f}),1)
        out={(r['slot'],r['base_xp']):r['native_xp'] for r in f}
        self.assertEqual(out,{(0,101):101,(0,257):257,(197,101):151,(197,257):385,(375,101):202,(375,257):514})
        self.assertTrue(all(r['arithmetic_original']==(r['slot']!=DIAG_ALIAS) for r in f))
    @unittest.skipUnless(all(os.getenv(x) for x in INPUTS),'exact owner donors and mGBA core required')
    def test_exact_native_proof_and_alias(self):
        gg=Path(os.environ[INPUTS[0]]).read_bytes();rr=Path(os.environ[INPUTS[1]]).read_bytes();core=os.environ[INPUTS[2]]
        j=json.loads(RECEIPT.read_bytes())
        original=foreign_alias(rr,gg)[0];self.assertEqual(digest(original),next(r['candidate_sha256'] for r in j['rows'] if r['foreign_candidate']))
        at=PROFILES[RR_ID][1]+44*ITEM_SLOT
        self.assertEqual(original[at:at+44],rr[at:at+44])
        self.assertEqual(original[XP_BRANCH:XP_EXIT],rr[XP_BRANCH:XP_EXIT])
        # New test run only for explicitly new acceptance. No gameplay or
        # real save is opened, changed, or published.
        for row in j['rows']:
            origin=row['origin'];cart=gg if origin==GG_ID else rr
            actual=run_probe(core,cart,origin,row['slot'],row['base_xp'],foreign_source=gg if row['foreign_candidate'] else None)
            self.assertEqual(actual,row)
if __name__=='__main__':unittest.main()
