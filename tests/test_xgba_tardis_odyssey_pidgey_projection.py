"""Synthetic-only tests; actual Odyssey witness not recovered after reset."""
import unittest,struct,sys,pathlib,hashlib
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import xgba_tardis_odyssey_shared as od
from xgba_tardis_odyssey_pidgey_projection import *
from xgba_tardis_hoenn_roster import Roster

def fixture():
    h=bytearray(32);struct.pack_into('<II',h,0,*PIDGEY_ID)
    h[8:18]=bytes([187]*6+[255]*4);h[18:20]=b'\x02\x02'
    h[20:27]=bytes([187]*4+[255]*3)
    g=struct.pack('<HHIBBH',16,0,27,0,70,0)
    a=struct.pack('<4H4B',*MOVES,*PP)
    e=bytes(12)
    m=struct.pack('<BBHII',0,55,3|(4<<7)|(4<<11),0x80000000|0x12345678,0)
    tail=struct.pack('<IBB7H',0,3,255,17,17,8,8,8,8,8)
    return bytes(h)+g+a+e+m+tail

class TestPidgeyProjection(unittest.TestCase):
    def setUp(self):
        self.original=fixture()
        self.anchor=patch.object(od,'PIDGEY_WITNESS_SHA',hashlib.sha256(self.original).hexdigest())
        self.anchor.start()
        self.addCleanup(self.anchor.stop)
        self.projected=project_fr(self.original)
        self.other=bytearray(100);struct.pack_into('<II',self.other,0,123,456)
        self.other=bytes(self.other)
        self.roster=Roster((self.other,), (EMPTY,)*420)
    def test_identity_pp_and_source_origin(self):
        before=self.original
        pid,ot,b=unpack_record(self.projected)
        self.assertEqual((pid,ot),PIDGEY_ID)
        self.assertEqual(struct.unpack_from('<4H',b['A']),MOVES)
        self.assertEqual(tuple(b['A'][8:]),PP)
        self.assertEqual(b['M'][1],FR_FOREIGN_MET)
        self.assertEqual(u32(b['M'],4),u32(before,72)&0x3fffffff)
        self.assertEqual(self.projected[80:], before[80:])
        self.assertEqual(before[69],55)
        self.assertEqual(before,fixture())
    def test_native_roundtrip(self):
        r=with_fr(self.roster,self.original)
        self.assertEqual(r.party[1], self.projected)
        restored,pos=split_fr(r,self.original)
        self.assertEqual(restored,self.roster);self.assertEqual(pos,1)
    def test_exact_hash_guard(self):
        with self.assertRaises(ValueError):project_fr(self.original[:69]+bytes([54])+self.original[70:])
    def test_mutation_guard(self):
        for off in (0,28,44,52,69,84,86):
            raw=bytearray(self.projected);raw[off]^=1
            with self.assertRaises(ValueError):split_fr(Roster((self.other,bytes(raw)),self.roster.boxes),self.original)
    def test_missing_duplicate_box_capacity(self):
        with self.assertRaises(ValueError):split_fr(self.roster,self.original)
        with self.assertRaises(ValueError):split_fr(Roster((self.projected,self.projected),self.roster.boxes),self.original)
        with self.assertRaises(ValueError):with_fr(Roster((self.projected,),self.roster.boxes),self.original)
        with self.assertRaises(ValueError):with_fr(Roster((self.other,)*6,self.roster.boxes),self.original)
        boxes=(self.projected[:80],)+(EMPTY,)*419
        with self.assertRaises(ValueError):split_fr(Roster((self.projected,),boxes),self.original)
    def test_production_anchor_refuses_synthetic(self):
        with patch.object(od,'PIDGEY_WITNESS_SHA','6a0fa4ee5fb80484e5a2ccba4962555292acb808f8e735e9f8a63450296f8434'):
            with self.assertRaises(ValueError):project_fr(self.original)

if __name__=='__main__':unittest.main()
