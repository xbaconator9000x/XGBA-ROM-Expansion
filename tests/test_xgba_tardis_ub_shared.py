import unittest,hashlib
from unittest.mock import patch
from xgba_tardis_shared_transition import *
from xgba_tardis_ub_shared import VAC,UB_STORAGE_SIZE,UB_PARTY_COUNT,UB_PARTY,UB_FLAG_OFFSET,project_ub_mon,restore_ub_mon,ub_roster,write_ub,ub_pockets,ub_write_pockets
from xgba_tardis_unbound_bag_witness import LAYOUT as U_LAYOUT,SIGNATURE,checksum as ucheck,TAILS,POCKETS,EXT_BASE
from test_xgba_tardis_hoenn_roster import mkmon
from test_xgba_tardis_shared_transition import base
def ubfixture(local_machine=False):
    raw=bytearray(131072);slots={i:i*4096 for i in range(14)}
    raw[0:8]=b'\xbb\xff'+bytes(6);raw[8]=0;raw[10:14]=b'ABCD'
    raw[4096+UB_PARTY:4096+UB_PARTY+600]=VAC*6
    for i in range(14):
        at=slots[i];struct.pack_into('<HHII',raw,at+0xff4,i,ucheck(raw[at:at+U_LAYOUT[i][1]]),SIGNATURE,1)
    if local_machine:
        offsets=[off for i,a,z in TAILS for off in range(slots[i]+a,slots[i]+z)]+[off for i in (30,31) for off in range(i*4096,i*4096+0xff0)]
        address=next(a for k,a,n in POCKETS if k=='machines')-EXT_BASE
        for j,value in enumerate(struct.pack('<HH',312,1),address):raw[offsets[j]]=value
    return bytes(raw)
class Test(unittest.TestCase):
    def setUp(self):
        self.policy=patch('xgba_tardis_ub_shared.UB_STORAGE_EMPTY_SHA',hashlib.sha256(bytes(UB_STORAGE_SIZE)).hexdigest());self.policy.start()
        self.addCleanup(self.policy.stop)
        h=base('hns',items=((28,1),),machines=((605,1),(632,1),(689,1)))
        self.h=modern_write_roster(h,'hns',modern_read_roster(h,'hns'),fictional_roster(modern_read_roster(h,'hns')))
        self.u=ubfixture(True)
    def test_party_native_reversible(self):
        raw=mkmon();u=project_ub_mon(raw);self.assertEqual(restore_ub_mon(raw,u),raw);self.assertEqual(u[28:32],bytes(4));self.assertEqual(u[69],255)
        bad=bytearray(u);bad[41]^=1
        with self.assertRaises(ValueError):restore_ub_mon(raw,bytes(bad))
    def test_escrow_bag_policy_and_reorder(self):
        u,d=stage(None,'heart-soul','unbound',1,self.h,self.u);pc,b=decode_state(d)
        self.assertEqual(len(ub_roster(u).party),6);self.assertFalse(any(m!=EMPTY for m in ub_roster(u).boxes));self.assertEqual(len(validate(pc)),9)
        self.assertEqual(ub_pockets(u),(('items',13,1),('machines',312,1)))
        self.assertEqual(dict(b.buckets)['borrius'],(('machines',312,1),))
        native_old=ub_roster(u);mutated=write_ub(u,Roster(native_old.party[::-1],native_old.boxes));mutated=ub_write_pockets(mutated,(('machines',312,1),))
        h,d=stage(d,'unbound','heart-soul',2,mutated,self.h)
        self.assertEqual(read_roster(h,'hns').party,read_roster(self.h,'hns').party[::-1]);self.assertEqual(read_roster(h,'hns').boxes,read_roster(self.h,'hns').boxes)
        self.assertEqual(native(h,'hns')[2],(('machines',689,1),('machines',605,1),('machines',632,1)))
        self.assertEqual(len(validate(decode_state(d)[0])),9)
    def test_empty_route_direct_to_kanto_and_back(self):
        from test_xgba_tardis_fr_shared import frblank
        h=base('hns',False);u,d=stage(None,'heart-soul','unbound',1,h,ubfixture());self.assertFalse(ub_roster(u).party)
        _,ss=ub_banks(u);self.assertFalse(u[ss[1]+UB_FLAG_OFFSET]&1);self.assertEqual(len(global_ids(d)),0)
        f,d=stage(d,'unbound','firered',2,u,frblank());self.assertFalse(read_roster(f,'fr').party)
        r,d=stage(d,'firered','heart-soul',3,f,h);self.assertFalse(read_roster(r,'hns').party)
        a,d=stage(d,'heart-soul','unbound',4,r,u);self.assertEqual(a,u);self.assertEqual(len(global_ids(d)),0)
    def test_storage_mutation_fails(self):
        u,d=stage(None,'heart-soul','unbound',1,self.h,self.u)
        g,s=ub_banks(u);bad=bytearray(u);at=s[5];bad[at+4]=1;struct.pack_into('<H',bad,at+0xff6,ucheck(bad[at:at+U_LAYOUT[5][1]]))
        with self.assertRaisesRegex(ValueError,'Unreviewed native UB compressed record'):stage(d,'unbound','heart-soul',2,bytes(bad),self.h)
    def test_box_geometry_unknown_outside_refused(self):
        u,d=stage(None,'heart-soul','unbound',1,self.h,self.u)
        g,sec=ub_banks(u);bad=bytearray(u);off=4+420*58;sid=5+off//4080;at=sec[sid]
        # First unreviewed native slot (box 15), cannot be silently included.
        bad[at+off%4080]=1;struct.pack_into('<H',bad,at+0xff6,ucheck(bad[at:at+U_LAYOUT[sid][1]]))
        with self.assertRaisesRegex(ValueError,'outside reviewed first fourteen boxes'):
            stage(d,'unbound','heart-soul',2,bytes(bad),self.h)
    def test_box_owner_duplicates_refuse(self):
        u,d=stage(None,'heart-soul','unbound',1,self.h,self.u)
        r=ub_roster(u);bad=Roster(r.party[:-1]+(r.party[0],),r.boxes)
        with self.assertRaises(ValueError):write_ub(u,bad)
if __name__=='__main__':unittest.main()
