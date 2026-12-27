import copy,json,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_item_compatibility import (Index,PROFILES,WORLD,analyze,identity_receipt,
    validate_definition,canonical_bytes,private_definitions,donor_definitions,name_key,FR_ID,GG_ID,RR_ID,HNS_ID,
    EE_ID,UB_ID,OD_ID)
from xgba_tardis_machine_bag import Profile,Rule,stage,reconcile

def encoded(s):
    return bytes([0 if c==' ' else 0xbb+ord(c)-65 for c in s]+[255]).hex()

def synthetic(origin,slot,name,pocket=1,hold=0,param=0,importance=0,description='TEST'):
    """Fictional exact-shape fixture. Not a donated ROM or actual native item."""
    rec=bytearray(48 if origin==EE_ID else 44)
    if origin in (HNS_ID,EE_ID):
        rec[28:31]=bytes([hold,param,(pocket<<3)|importance])
    else:
        rec[18:20]=bytes([hold,param]);rec[26]=pocket;rec[24]=importance
    return dict(origin=dict(id=origin,sha256=PROFILES[origin][0]),native_slot=slot,
        canonical_id=f'{origin}.item.{slot:04x}',name_raw=encoded(name),description_raw=encoded(description),
        native_record_raw=rec.hex(),hold_effect_native=hold,hold_parameter_native=param,
        pocket_native=pocket,importance_native=importance,existing_bag_rule=None)

class Compatibility(unittest.TestCase):
    def setUp(self):self.i=Index()

    def test_complete_seven_profile_index(self):
        d=self.i.doc();self.assertEqual(len(d['bindings']),581)
        self.assertEqual(set(d['origins']),set(PROFILES))
        self.assertEqual(sum(x['reviewed_shared'] for x in d['origins'].values()),324)
        self.assertEqual(sum(x['regional'] for x in d['origins'].values()),239)
        self.assertEqual(sum(x['held_identity_only'] for x in d['origins'].values()),18)
        self.assertEqual(d['coverage']['all_directed_decisions'],581*6)
        self.assertEqual(len(d['coverage']['routes']),42)
        self.assertFalse(d['native_save_written'])
        self.assertEqual(d['coverage']['status_counts']['reviewed-reference:same-semantic-and-policy'],598)
        self.assertEqual(len(d['origin_effect_receipts']),5)
        egg=next(r for r in d['origin_effect_receipts'] if r['name']=='KINDER EGG')
        self.assertEqual((egg['source_origin'],egg['source_native_slot'],egg['hold_effect_native'],egg['hold_parameter_native']),(GG_ID,197,40,0))
        self.assertFalse(egg['native_effect_execution_verified'])
        self.assertEqual(canonical_bytes(d),canonical_bytes(Index().doc()))

    def test_potion_equivalence_by_name_not_id(self):
        for origin,slot in ((FR_ID,13),(RR_ID,13),(UB_ID,13),(HNS_ID,28),(EE_ID,28)):
            result=self.i.match(FR_ID,13,origin)
            self.assertEqual(result['destination_slot'],slot)
        # Ghost's Rage Candy Bar occupies the stock Potion ID. It is not a Potion.
        self.assertEqual(self.i.match(FR_ID,13,GG_ID)['status'],'escrow')
        self.assertEqual(self.i.match(GG_ID,13,FR_ID)['status'],'origin-custody')
        self.assertIsNone(self.i.match(GG_ID,13,FR_ID)['destination_slot'])

    def test_ball_mapping(self):
        for origin,slot in ((FR_ID,4),(GG_ID,4),(RR_ID,4),(HNS_ID,1),(EE_ID,1)):
            self.assertEqual(self.i.match(FR_ID,4,origin)['destination_slot'],slot)
        self.assertEqual(self.i.match(FR_ID,2,GG_ID)['status'],'escrow')

    def test_regional_key_and_hm_never_equivalent(self):
        key=next(b for b in self.i.bindings if b.origin==FR_ID and b.category=='key')
        self.assertEqual(self.i.match(FR_ID,key.native_slot,HNS_ID)['status'],'regional')
        for b in self.i.bindings:
            if b.scope=='regional':
                for other in PROFILES:
                    if other!=b.origin:self.assertIsNone(self.i.match(b.origin,b.native_slot,other)['destination_slot'])
        self.assertEqual(self.i.match(HNS_ID,689,EE_ID)['reason'],'regional-key-or-machine')

    def test_tm_move_and_acquired_policy(self):
        self.assertEqual(self.i.refs[(HNS_ID,616)].policy,'reusable')
        self.assertEqual(self.i.match(HNS_ID,616,RR_ID)['reason'],'source-opt-in-checkpoint-required')
        self.assertEqual(self.i.match(HNS_ID,616,RR_ID,allow_opt_in=True)['destination_slot'],323)
        self.assertEqual(self.i.match(HNS_ID,616,EE_ID,allow_opt_in=True)['reason'],'policy-or-regional-conflict')
        self.assertEqual(self.i.match(HNS_ID,605,FR_ID)['destination_slot'],312)
        self.assertEqual(self.i.match(HNS_ID,632,EE_ID)['status'],'escrow')
        # Same native move but one reusable entitlement vs a consumable.
        self.assertEqual(self.i.match(RR_ID,323,FR_ID)['reason'],'source-opt-in-checkpoint-required')
        self.assertEqual(self.i.match(RR_ID,323,FR_ID,allow_opt_in=True)['reason'],'policy-or-regional-conflict')
        self.assertEqual(self.i.match(FR_ID,323,RR_ID,allow_opt_in=True)['status'],'escrow')
        self.assertEqual(self.i.match(OD_ID,328,FR_ID)['status'],'regional')
        # Reconciliation of pre-existing ledger never upgrades or duplicates a TM.
        p=Profile('t','pin',(Rule(1,'tm:FLAMETHROWER','single-use'),))
        projection=stage(p,(('tm:FLAMETHROWER','single-use',2),('tm:FLAMETHROWER','reusable',1)))
        self.assertEqual(projection.native,((1,2),))
        after,_=reconcile(projection,((1,1),))
        self.assertEqual(after,(('tm:FLAMETHROWER','reusable',1),('tm:FLAMETHROWER','single-use',1)))

    def test_held_identity_is_not_destination_effect(self):
        left=self.i.refs[(FR_ID,200)];right=self.i.refs[(HNS_ID,472)]
        self.assertEqual(left.key,right.key);self.assertNotEqual(left.hold_effect_native,right.hold_effect_native)
        self.assertEqual(self.i.match(FR_ID,200,HNS_ID)['reason'],'held-destination-effect-unverified')
        self.assertEqual(self.i.match(GG_ID,200,FR_ID)['reason'],'unreviewed-item')
        self.assertEqual(self.i.match(FR_ID,200,FR_ID)['destination_slot'],200)
        # A unique custom held item must retain its origin + exact effect identity.
        egg=synthetic(GG_ID,201,'KINDER EGG',hold=222,param=15)
        receipt=identity_receipt(egg)
        self.assertEqual(receipt['identity'],[GG_ID+'.item.00c9','unknown'])
        self.assertEqual(receipt['hold_effect_native'],222)
        self.assertEqual(receipt['hold_parameter_native'],15)
        self.assertEqual(receipt['effect_support'],'native-origin-only')
        self.assertIsNone(self.i.match(GG_ID,201,FR_ID)['destination_slot'])

    def test_synthetic_candidates_reject_equal_id_and_unproven_equal_names(self):
        a=synthetic(FR_ID,201,'ALPHA',hold=42,param=7)
        b=synthetic(GG_ID,201,'BETA',hold=42,param=7)
        c=synthetic(RR_ID,202,'ALPHA',hold=42,param=9)
        d=synthetic(UB_ID,205,'ALPHA',hold=42,param=7)
        e=synthetic(OD_ID,202,'ALPHA',pocket=2,importance=1)
        result=analyze([a,b,c,d,e]);reasons=result['suggestion_counts']
        self.assertIn('same-slot-different-name-rejected',reasons)
        self.assertIn('held-effect-parameter-conflict-review-only',reasons)
        self.assertIn('same-held-code-not-proof-of-effective-behaviour',reasons)
        self.assertIn('regional-or-unknown-pocket-no-equivalence',reasons)
        self.assertTrue(all(not row['explicit_runtime_change'] for row in result['candidates']))
        self.assertFalse(result['native_runtime_enabled'])

    def test_untrusted_metadata_refused(self):
        d=synthetic(GG_ID,201,'ALPHA')
        for key,value in [('native_slot',202),('hold_parameter_native',99),('pocket_native',2),('native_record_raw','00')]:
            bad={**d,key:value}
            with self.assertRaises(ValueError):validate_definition(bad,self.i)
        bad=copy.deepcopy(d);bad['origin']['sha256']='0'*64
        with self.assertRaises(ValueError):validate_definition(bad,self.i)
        with self.assertRaises(ValueError):analyze([d,d])
        with self.assertRaises(ValueError):self.i.match('fake',1,FR_ID)
        # A synthetic impostor cannot assert the pre-existing RR native witness.
        with self.assertRaisesRegex(ValueError,'record hash drift'):
            validate_definition(synthetic(RR_ID,13,'POTION'),self.i)

    @unittest.skipUnless(os.getenv('XGBA_GHOST_GREY_DONOR') and os.getenv('XGBA_RADICAL_RED_DONOR'),'owner-provided exact pair needed')
    def test_exact_private_pair_candidate_audit(self):
        inputs=[(GG_ID,os.environ['XGBA_GHOST_GREY_DONOR']),(RR_ID,os.environ['XGBA_RADICAL_RED_DONOR'])]
        definitions=list(donor_definitions(inputs));result=analyze(definitions)
        self.assertEqual(result['counts'],{GG_ID:315,RR_ID:748})
        self.assertEqual(result['existing_reviewed_definitions_seen'],13)
        self.assertEqual(result['suggestion_counts']['same-slot-different-name-rejected'],153)
        self.assertEqual(result['suggestion_counts']['held-effect-parameter-conflict-review-only'],13)
        self.assertEqual(result['suggestion_counts']['reviewed-reference:same-semantic-and-policy'],2)
        refs={(d['origin']['id'],d['native_slot']):d for d in definitions}
        for actual in self.i.doc()['origin_effect_receipts']:
            d=refs[(actual['source_origin'],actual['source_native_slot'])]
            self.assertEqual(name_key(bytes.fromhex(d['name_raw'])),actual['name'])
            receipt=identity_receipt(d,self.i)
            self.assertTrue(all(actual[k]==v for k,v in receipt.items()))
        gg=identity_receipt(refs[(GG_ID,197)],self.i);rr=identity_receipt(refs[(RR_ID,197)],self.i)
        self.assertNotEqual(gg['identity'],rr['identity'])
        self.assertEqual((gg['hold_effect_native'],gg['hold_parameter_native']),(rr['hold_effect_native'],rr['hold_parameter_native']))
        print('Exact private pair verified 1,063 definitions, 5 origin receipts;',result['suggestion_counts'])

    @unittest.skipUnless(os.getenv('XGBA_SHARED_ITEM_MANIFEST'),'owner-provided private sidecar needed')
    def test_private_catalogue(self):
        result=analyze(private_definitions(os.environ['XGBA_SHARED_ITEM_MANIFEST']))
        self.assertEqual(sum(result['counts'].values()),4213)
        self.assertEqual(set(result['counts']),set(PROFILES))
        self.assertGreater(result['existing_reviewed_definitions_seen'],500)
        self.assertFalse(result['native_runtime_enabled'])
        print('Actual private catalogue review summary:',result['counts'],result['suggestion_counts'])

if __name__=='__main__':unittest.main()
