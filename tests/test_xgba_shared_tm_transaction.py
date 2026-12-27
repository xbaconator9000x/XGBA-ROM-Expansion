import copy,json,unittest
from unittest.mock import patch
from xgba_shared_tm_transaction import *
from xgba_shared_tm_transaction import _project_row
from xgba_item_compatibility import HNS_ID,FR_ID,GG_ID

class SharedTM(unittest.TestCase):
    def setUp(self):
        self.s=Ownership(2,tuple(sorted((lot(RR_ID,323,1),lot(EE_ID,616,2),lot(FR_ID,323,1),lot(HNS_ID,632,1)))))
    def test_one_logical_move_multiple_origin_lots(self):
        rows=presentation(self.s,RR_ID)
        f,r=rows
        self.assertEqual(f['semantic'],SEMANTIC)
        self.assertEqual((f['reusable'],f['consumable'],f['native_slot'],f['selected_origin_lot']),(1,3,323,(RR_ID,323)))
        self.assertEqual(len(f['lots']),3)
        self.assertEqual(r['semantic'],'tm:ROOST');self.assertFalse(r['usable'])
        self.assertTrue(all(not x['usable'] and x['native_slot'] is None for x in presentation(self.s,GG_ID)))
    def test_default_reusable_then_consumable(self):
        self.assertEqual(select(self.s,SEMANTIC).key,(RR_ID,323))
        self.assertEqual(select(self.s,SEMANTIC,(FR_ID,323)).key,(FR_ID,323))
        self.assertEqual(select(Ownership(2,(lot(EE_ID,616,1),)),SEMANTIC).key,(EE_ID,616))
        with self.assertRaises(ValueError):select(self.s,SEMANTIC,(GG_ID,323))
    def test_exact_lot_debit_equal_slot_not_merged(self):
        x=select(self.s,SEMANTIC,(EE_ID,616));n=debit(self.s,x,True)
        self.assertEqual([(l.key,l.quantity) for l in n.lots],[(l.key,1) for l in self.s.lots])
        self.assertEqual(debit(self.s,select(self.s,SEMANTIC),True),self.s)
        self.assertEqual(debit(self.s,x,False),self.s)
    def test_bad_ownership_rejected(self):
        for bad in (replace(self.s,lots=self.s.lots+self.s.lots),replace(self.s,generation=-1),
                    replace(self.s,lots=(replace(lot(RR_ID,323,1),policy='single-use'),)),
                    replace(self.s,lots=(replace(lot(EE_ID,616,1),donor_sha=ROOT_HASH),))):
            with self.assertRaises(ValueError):validate(bad)
        for origin,slot,q in ((RR_ID,323,2),(FR_ID,364,1),(FR_ID,1,1),(EE_ID,689,1),(EE_ID,616,0)):
            with self.assertRaises(ValueError):lot(origin,slot,q)
    def test_serialization_strict(self):
        view=View(RR_ID,'1'*64,7,((323,1),),'2'*64)
        s=replace(self.s,views=(view,),previous_receipt='3'*64)
        doc=json.loads(json.dumps(ownership_document(s)))
        self.assertEqual(ownership_from_document(doc),s)
        for mutant in (lambda d:d.update(schema='x'),lambda d:d['state']['lots'][0].update(quantity=-1),
                       lambda d:d['state']['views'][0].update(row=[[364,1]]),
                       lambda d:d['state']['lots'][0].update(origin=[]),
                       lambda d:d['state']['views'][0].update(receipt='invalid')):
            bad=copy.deepcopy(doc);mutant(bad)
            with self.assertRaises(ValueError):ownership_from_document(bad)
    def test_cache_vs_unregistered_physical_projection(self):
        rom=b'fictional';old=b'base';stage=b'staged'
        sn=Snapshot(RR_ID,3,b'c',b'',((323,1),),(('keys',364,1),),b'trainer',())
        with patch('xgba_shared_tm_transaction.inspect',return_value=sn),patch('xgba_shared_tm_transaction._project_row',return_value=stage):
            with self.assertRaisesRegex(ValueError,'unregistered'):prepare(self.s,RR_ID,rom,old)
            v=View(RR_ID,digest(old),3,((323,1),),'2'*64)
            state=replace(self.s,views=(v,))
            p,s=prepare(state,RR_ID,rom,old)
            self.assertEqual((s,p.selected), (stage,(RR_ID,323)))
            with self.assertRaisesRegex(ValueError,'stale destination'):prepare(state,RR_ID,rom,b'new')
        with self.assertRaisesRegex(ValueError,'escrow-only'):prepare(self.s,GG_ID,rom,old)
    def test_prepared_projection_must_be_exact(self):
        p=Plan(seal(self.s),self.s.generation,RR_ID,(RR_ID,323),SEMANTIC,'1'*64,digest(b'abc'),1,'2'*64,((323,1),))
        for state,plan,raw in ((replace(self.s,generation=3),p,b'abc'),(self.s,p,b'abc!'),(self.s,replace(p,state_sha=ROOT_HASH),b'abc')):
            with self.assertRaises(ValueError):checked_plan(state,plan,b'not ROM',raw)
