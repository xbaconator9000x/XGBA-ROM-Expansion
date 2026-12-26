import unittest
from dataclasses import replace
from test_xgba_tardis_hoenn_roster import mkmon,fixture
from xgba_tardis_shared_transition import *
def base(mode,party=True,items=(),machines=(),balls=()):
    raw=fixture(mode,mkmon())
    layout,count,offset=SCHEMAS[mode];g,s=checked_sections(raw,layout)
    out=bytearray(raw);z=s[0];b=s[1]
    out[z:z+8]=b'\xbb\xff'+bytes(6);out[z+8]=0;out[z+10:z+14]=b'ABCD'
    if not party:out[b+count]=0;out[b+offset:b+offset+600]=bytes(600)
    for key,rows in [('items',items),('balls',balls),('machines',machines)]:put_pocket(out,s,FIELDS[mode][key],rows,mode)
    # The synthetic full-party ownership tests model a post-rescue region.
    if mode=='ee':
        flag=EE_FLAGS+0x52//8;out[s[1+flag//3968]+flag%3968]|=1<<(0x52%8)
        check_crc(out,s,layout,[1+flag//3968])
    check_crc(out,s,layout,[0,1,2]);return bytes(out)
class Test(unittest.TestCase):
    def setUp(self):
        self.h=base('hns',items=((28,1),),machines=((605,1),(632,1),(689,1)))
        self.e=base('ee',False,machines=((689,1),))
        self.h=write_roster(self.h,'hns',read_roster(self.h,'hns'),fictional_roster(read_roster(self.h,'hns')))
    def test_pre_rescue_full_party_refused(self):
        raw=bytearray(self.e);_,sec=checked_sections(raw,EE_LAYOUT);flag=EE_FLAGS+0x52//8;raw[sec[1+flag//3968]+flag%3968]&=~(1<<(0x52%8));check_crc(raw,sec,EE_LAYOUT,[1+flag//3968])
        with self.assertRaisesRegex(ValueError,"one free party slot"):stage(None,"heart-soul","emerald",1,self.h,bytes(raw))
    def test_roundtrip(self):
        e,doc=stage(None,'heart-soul','emerald',1,self.h,self.e)
        pc,bag=decode_state(doc);self.assertEqual(len(pc.slots),2100)
        self.assertEqual(len(validate(pc)),9)
        self.assertIn(('tm:ROOST','single-use',1),project(bag,load_profiles()['hoenn'])[0].escrow)
        self.assertEqual(native(e,'ee')[2],(('items',28,1),('machines',689,1),('machines',605,1)))
        old=read_roster(e,'ee'); boxes=list(old.boxes);boxes[1],boxes[0]=boxes[0],EMPTY
        moved=Roster((old.party[1],old.party[0],*old.party[2:]),tuple(boxes))
        after=bytearray(write_roster(e,'ee',old,moved));g,s,n=native(after,'ee')
        write_pocket(after,s,EE_ITEMS,());write_pocket(after,s,EE_TM,((689,1),));check_crc(after,s,EE_LAYOUT,[1])
        h,final=stage(doc,'emerald','heart-soul',2,bytes(after),self.h)
        self.assertEqual(native(h,'hns')[2],(('machines',689,1),('machines',632,1)))
        self.assertEqual(read_roster(h,'hns'),restore_johto_origins(read_roster(self.h,'hns'),moved))
        self.assertTrue(all(met_location(m)==63 for m in read_roster(h,'hns').party))
        self.assertEqual(len(validate(decode_state(final)[0])),9)
        self.assertEqual(doc['pc']['generation'],2);self.assertEqual(final['pc']['generation'],3)
        # Story sentinel outside ownership is preserved by exact native write checks.
        self.assertEqual(h[13*4096+1870:13*4096+1874],b'KEEP')
        for args in [(doc,'emerald','heart-soul',1,bytes(after),self.h),(doc,'emerald','heart-soul',2,bytes(after),self.h+b'\0')]:
            with self.assertRaises(ValueError):stage(*args)
    def test_hidden_page_records(self):
        e,doc=stage(None,'heart-soul','emerald',1,self.h,self.e)
        pc,bag=decode_state(doc);slots=list(pc.slots);d=slots[49];slots[49]=EMPTY;slots[-1]=d
        # Actual active page must reflect the selected canonical window.
        pc=replace(pc,slots=tuple(slots));e=write_roster(e,'ee',read_roster(e,'ee'),page(pc,0).native)
        doc=encode(pc,bag,doc['dormant'],doc['generations'])
        h,new=stage(doc,'emerald','heart-soul',2,e,self.h)
        q,_=decode_state(new);self.assertEqual(q.slots[-1],d);self.assertEqual(len(validate(q)),9)
        self.assertEqual(page(q,4).native.boxes[-1],d)
    def test_refuse_unknown_and_duplicate(self):
        e,doc=stage(None,'heart-soul','emerald',1,self.h,self.e)
        old=read_roster(e,'ee')
        deleted=write_roster(e,'ee',old,Roster(old.party[:-1],old.boxes))
        with self.assertRaises(ValueError):stage(doc,'emerald','heart-soul',2,deleted,self.h)
        with self.assertRaises(ValueError):stage(None,'emerald','heart-soul',1,e,self.h)
        occupied=base('ee',True)
        with self.assertRaises(ValueError):stage(None,'heart-soul','emerald',1,self.h,occupied)
if __name__=='__main__':unittest.main()
