"""Narrow FR starter custody -> reviewed native EE representation -> exact FR recovery."""
import unittest,struct
from xgba_tardis_shared_transition import *
from xgba_tardis_fr_custody import ee_project,ee_restore,hns_project,starter_id,with_local,split_native
from test_xgba_tardis_fr_custody import fixture as acquired
from test_xgba_tardis_fr_shared import frblank
from test_xgba_tardis_shared_transition import base
from xgba_tardis_shared_potion import Identity

def ee_blank_fixture():
    raw=bytearray(base('ee',False));_,s,_=native(raw,'ee')
    struct.pack_into('<hhbb',raw,s[1],2,17,0,9);check_crc(raw,s,EE_LAYOUT,[1]);return bytes(raw)

def first_hns():
    raw=bytearray(base('hns',False));_,s,_=native(raw,'hns')
    raw[s[0]:s[0]+8]=b'\xbb'*7+b'\xff';check_crc(raw,s,EXPECTED_TABLE,[0]);return bytes(raw)

class TestEeCustody(unittest.TestCase):
    def test_empty_guard_and_flag(self):
        h=first_hns();target=ee_blank_fixture();e,doc=stage(None,'heart-soul','emerald',1,h,target)
        self.assertEqual(global_ids(doc),frozenset());_,s,_=native(e,'ee')
        flag=EE_FLAGS+EE_FLAG//8;fo=s[1+flag//3968]+flag%3968
        self.assertFalse(e[fo]&(1<<(EE_FLAG%8)));self.assertFalse(read_roster(e,'ee').party)
        self.assertEqual(e[s[1]+EE_PARTY:s[1]+EE_PARTY+600],target[s[1]+EE_PARTY:s[1]+EE_PARTY+600])
        r,doc=stage(doc,'emerald','heart-soul',2,e,h);self.assertFalse(read_roster(r,'hns').party)
        with self.assertRaisesRegex(ValueError,'empty-party'):stage(None,'heart-soul','emerald',1,h,base('ee',False))
    def test_sole_fr_native_expanded_roundtrip(self):
        h=first_hns();f,doc=stage(None,'heart-soul','firered',1,h,frblank())
        raw=acquired(ot=int.from_bytes(b'ABCD','little'));f=write_fr(f,Roster((raw,),(EMPTY,)*420))
        e,doc=stage(doc,'firered','emerald',2,f,ee_blank_fixture());self.assertEqual(read_roster(e,'ee').party,(ee_project(raw),));self.assertEqual(len(global_ids(doc)),1)
        p=read_roster(e,'ee').party[0];_,_,b=unpack_record(p)
        self.assertEqual(b['M'][1],88);self.assertEqual(u16(b['M'],2)&0x7fff,5|4<<7)
        self.assertEqual(unpack_record(raw)[2]['M'][4:8],b['M'][4:8]);self.assertEqual(unpack_record(raw)[2]['E'],b['E'])
        r,doc=stage(doc,'emerald','firered',3,e,f);self.assertEqual(read_roster(r,'fr').party,(raw,));self.assertEqual(r,f);self.assertEqual(len(global_ids(doc)),1)
    def test_reverse_bounded_native_changes(self):
        raw=acquired();owner=Identity(bytes([187])*7+b'\xff',0,(9876).to_bytes(4,'little'))
        p=ee_project(raw);_,_,blocks=unpack_record(p);g=bytearray(blocks['G']);put32(g,4,140);g[9]=71;blocks['G']=bytes(g)
        a=bytearray(blocks['A']);a[8]=34;blocks['A']=bytes(a)
        ev=bytearray(blocks['E']);ev[5]=1;blocks['E']=bytes(ev)
        h=bytearray(p[:32]);put16(h,30,2);tail=bytearray(p[80:]);put16(tail,6,17)
        actual=pack_record(h,blocks,tail);canonical=ee_restore(raw,actual,owner)
        self.assertEqual(ee_project(canonical),actual);self.assertEqual(starter_id(canonical),starter_id(raw));self.assertEqual(unpack_record(canonical)[2]['M'],unpack_record(raw)[2]['M'])
        bad=bytearray(actual[80:]);bad[0]=1
        with self.assertRaises(ValueError):ee_restore(raw,pack_record(h,blocks,bad),owner)
        blocks['M']=bytes([0,87])+blocks['M'][2:]
        with self.assertRaises(ValueError):ee_restore(raw,pack_record(h,blocks,tail),owner)
    def test_corrupted_or_unsupported_projection_refuses(self):
        raw=acquired();owner=Identity(bytes([187])*7+b'\xff',0,(9876).to_bytes(4,'little'));p=ee_project(raw)
        corrupt=bytearray(p);corrupt[32]^=1
        with self.assertRaises(ValueError):ee_restore(raw,bytes(corrupt),owner)
        with self.assertRaises(ValueError):ee_restore(raw,hns_project(raw),owner)
        with self.assertRaises(ValueError):ee_restore(raw,ee_project(acquired(pid=2)),owner)

if __name__=='__main__':unittest.main()
