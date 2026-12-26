"""Synthetic saved-checkpoint transactions, not native gameplay."""
import unittest
from xgba_tardis_shared_transition import *
from test_xgba_tardis_shared_transition import base
from test_xgba_tardis_fr_shared import frblank

def setp(raw,mode,key,rows):
    _,sec,_=native(raw,mode);out=bytearray(raw);field=FIELDS[mode][key]
    put_pocket(out,sec,field,rows,mode)
    check_crc(out,sec,SCHEMAS[mode][0],{sid for sid,_,_ in field_spans(sec,field,mode)})
    return bytes(out)

def iid(mode,name):
    return load_profiles()[PROFILE[mode]].shared[('item:'+name,'single-use')].item_id

def qty(doc):
    return {s:q for s,p,q in decode_state(doc)[1].shared}

class OrdinaryItems(unittest.TestCase):
    def test_roundtrip_use_and_local_preservation(self):
        h=setp(base('hns'),'hns','ordinary',((iid('hns','REPEL'),4),(iid('hns','LEAF_STONE'),2),(2000,1)))
        f,d=stage(None,'heart-soul','firered',1,h,frblank())
        self.assertEqual(set(read_pocket(f,native(f,'fr')[1],FR_ITEMS,'fr')), {(iid('fr','REPEL'),4),(iid('fr','LEAF_STONE'),2)})
        f=setp(f,'fr','items',((iid('fr','REPEL'),3),(iid('fr','LEAF_STONE'),1),(iid('fr','MAX_REPEL'),2)))
        e,d2=stage(d,'firered','emerald',2,f,base('ee',False))
        self.assertEqual(set(read_pocket(e,native(e,'ee')[1],EE_ITEMS,'ee')), {(iid('ee','REPEL'),3),(iid('ee','LEAF_STONE'),1),(iid('ee','MAX_REPEL'),2)})
        out,d3=stage(d2,'emerald','heart-soul',3,e,h)
        self.assertEqual(set(read_pocket(out,native(out,'hns')[1],HNS_ORDINARY,'hns')), {(iid('hns','REPEL'),3),(iid('hns','LEAF_STONE'),1),(iid('hns','MAX_REPEL'),2),(2000,1)})
        self.assertEqual(global_ids(d),global_ids(d3));self.assertEqual(d3['ordinary_pockets'],['hns'])
    def test_legacy_three_region_independently_owned_stocks(self):
        # Model R22: active FR and dormant EE tracked the two different native
        # local stocks, but H&S ordinary wasn't read at all.
        h=base('hns');e,d=stage(None,'heart-soul','emerald',1,h,base('ee',False))
        f,d=stage(d,'emerald','firered',2,e,frblank())
        h=setp(h,'hns','ordinary',((iid('hns','REPEL'),2),(2000,1)))
        e=setp(e,'ee','items',((iid('ee','REPEL'),3),(2001,1)))
        f=setp(f,'fr','items',((iid('fr','REPEL'),4),))
        d.pop('ordinary_catalog');d.pop('ordinary_pockets')
        d['dormant']['hns']=digest(h);d['dormant']['ee']=digest(e)
        d['bag']['buckets']=[['johto',[]],['firered',[['items',iid('fr','REPEL'),5]]],['hoenn',sorted([['items',iid('ee','REPEL'),3],['items',2001,1]])]]
        out,d2=stage(d,'firered','heart-soul',3,f,h)
        self.assertEqual(qty(d2)['item:REPEL'],9)
        self.assertEqual(set(read_pocket(out,native(out,'hns')[1],HNS_ORDINARY,'hns')), {(iid('hns','REPEL'),9),(2000,1)})
        newe,d3=stage(d2,'heart-soul','emerald',4,out,e)
        self.assertEqual(qty(d3)['item:REPEL'],9)
        self.assertEqual(set(read_pocket(newe,native(newe,'ee')[1],EE_ITEMS,'ee')), {(iid('ee','REPEL'),9),(2001,1)})
        newh,d4=stage(d3,'emerald','heart-soul',5,newe,out)
        self.assertEqual(qty(d4)['item:REPEL'],9)
        self.assertEqual(global_ids(d),global_ids(d4))
    def test_legacy_overflow_refuses_transaction(self):
        h=base('hns');f,d=stage(None,'heart-soul','firered',1,h,frblank())
        h=setp(h,'hns','ordinary',((iid('hns','REPEL'),900),));f=setp(f,'fr','items',((iid('fr','REPEL'),100),))
        d.pop('ordinary_catalog');d.pop('ordinary_pockets');d['dormant']['hns']=digest(h)
        before=copy.deepcopy(d)
        with self.assertRaisesRegex(ValueError,'stack capacity'):stage(d,'firered','heart-soul',2,f,h)
        self.assertEqual(d,before)
        self.assertEqual(qty(d),{})
    def test_wrong_hns_pocket_and_overflow(self):
        h=base('hns');bad=setp(h,'hns','items',((iid('hns','REPEL'),1),))
        with self.assertRaisesRegex(ValueError,'wrong native pocket'):native(bad,'hns')
        with self.assertRaisesRegex(ValueError,'stack capacity'):setp(h,'hns','ordinary',((iid('hns','REPEL'),1000),))
        full=setp(h,'hns','ordinary',tuple((2000+i,1) for i in range(236)))
        self.assertEqual(len(read_pocket(full,native(full,'hns')[1],HNS_ORDINARY,'hns')),236)
        with self.assertRaisesRegex(ValueError,'capacity'):setp(full,'hns','ordinary',tuple((2000+i,1) for i in range(237)))

if __name__=='__main__':unittest.main()
