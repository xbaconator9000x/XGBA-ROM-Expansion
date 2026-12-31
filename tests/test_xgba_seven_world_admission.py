"""Grouped native receipt admission; exact archives are owner-private."""
import json,os,unittest
from pathlib import Path
from xgba_seven_world_admission import *

class AdmissionMatrix(unittest.TestCase):
    def test_scope_not_cart_count(self):
        self.assertEqual(len(PROFILES),7)
        self.assertEqual(sum(c.owner_scope=='existing-scoped-owner' for c in CAPABILITIES),3)
        self.assertEqual(sum(c.owner_scope=='dormant-mount' for c in CAPABILITIES),4)
        self.assertEqual(audit_registry({})['emerald']['status'],'blocked')
        with self.assertRaises(ValueError):admit('emerald',b'',b'',b'',b'')
        with self.assertRaises(ValueError):audit_registry({'unknown':()})

    def test_escrow_refuses_collisions_and_active_scope(self):
        def a(w,ids,scope='dormant-mount'):
            return Admission(w,'r',1,'f','c','t',ids,(),'p','s','b',scope)
        rows=(a('firered',()),a('unbound',()),a('odyssey',('a','b')))
        self.assertEqual(dormant_escrow(rows,('c',))['odyssey']['local_ids'],('a','b'))
        with self.assertRaises(ValueError):dormant_escrow(rows,('a',))
        with self.assertRaises(ValueError):dormant_escrow((*rows,a('other',('b',))),())
        with self.assertRaises(ValueError):dormant_escrow((a('heart-soul',(), 'existing-scoped-owner'),),())

    @unittest.skipUnless(os.getenv('XGBA_NATIVE_ADMISSION_MANIFEST'),'exact private native receipts required')
    def test_exact_native_group(self):
        paths=json.loads(Path(os.environ['XGBA_NATIVE_ADMISSION_MANIFEST']).read_text())
        rows={}
        for world,files in paths.items():
            data=tuple(Path(x).read_bytes() for x in files)
            before=tuple(digest(x) for x in data)
            a=admit(world,*data);rows[world]=a
            with self.assertRaises(ValueError):admit(world,data[0],bytes(len(data[1])),*data[2:])
            with self.assertRaises(ValueError):admit(world,*data[:3],bytes(len(data[3])))
            self.assertEqual(tuple(digest(Path(x).read_bytes()) for x in files),before)
        expected={'heart-soul':(26,3,1),'ghost-grey':(9,3,1),'radical-red':(21,2,2),'firered':(1,0,0),'unbound':(1,0,0),'odyssey':(1,2,0)}
        if 'emerald' in paths:expected['emerald']=(1,0,0)
        self.assertEqual({w:(a.native_generation,len(a.party_ids),len(a.boxed_ids)) for w,a in rows.items()},expected)
        canonical=set(rows['heart-soul'].party_ids+tuple(x for _,x in rows['heart-soul'].boxed_ids))
        local=dormant_escrow(tuple(rows[w] for w in ('firered','unbound','odyssey')),canonical)
        self.assertEqual(tuple(len(v['local_ids']) for v in local.values()),(0,0,2))
        self.assertEqual(set(local),{'firered','unbound','odyssey'})
if __name__=='__main__':unittest.main()
