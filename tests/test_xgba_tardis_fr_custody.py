"""Reviewed source-native Pallet gift custody must reject duplication/loss."""
import unittest,struct
from xgba_tardis_fr_custody import *
from xgba_tardis_hoenn_roster import pack_record
from xgba_tardis_shared_potion import Identity

def fixture(pid=1234,ot=9876):
    header=bytearray(32);struct.pack_into('<II',header,0,pid,ot)
    header[8:18]=bytes([188,255])+bytes(8)
    header[18:20]=b'\x02\x02';header[20:27]=bytes([187])*7
    return pack_record(header,dict(G=struct.pack('<HHIBBH',1,0,135,0,70,0),A=struct.pack('<4H4B',33,45,0,0,35,40,0,0),E=bytes(12),M=struct.pack('<BBHII',0,88,5|4<<7|4<<11,0,0)),struct.pack('<IBB7H',0,5,255,19,19,10,11,9,11,10))
class TestCustody(unittest.TestCase):
    def test_roundtrip(self):
        raw=fixture();owner=Identity(bytes([187])*7+b'\xff',0,(9876).to_bytes(4,'little'))
        self.assertEqual(starter_id(raw,owner),(1234,9876))
        c=dict(origin='firered:pallet:starter',record=raw.hex(),position=0)
        self.assertEqual(validate_custody(c),((1234,9876),raw,0))
        self.assertEqual(with_local(Roster((),(EMPTY,)*420),c).party,(raw,))
    def test_wrong_ot(self):
        with self.assertRaises(ValueError):starter_id(fixture(),Identity(b'\xbb'*7+b'\xff',0,b'\x00'*4))
    def test_custody_malformed(self):
        c=dict(origin='firered:pallet:starter',record=fixture().hex(),position=6)
        with self.assertRaises(ValueError):validate_custody(c)
        with self.assertRaises(ValueError):validate_custody(dict(origin=c['origin'],record=fixture()[:80].hex(),position=0))
    def test_box_projection(self):
        raw=fixture();c=dict(origin='firered:pallet:starter',record=raw.hex(),position=419,boxed=True)
        r=Roster((),(EMPTY,)*420)
        h=with_local(r,c,mode='hns');self.assertEqual(h.boxes[419],hns_project(raw)[:80])
        fr=with_local(r,c);self.assertEqual(fr.boxes[419],raw[:80])
        occupied=list(r.boxes);occupied[419]=bytes([1])*80
        with self.assertRaises(ValueError):with_local(Roster((),tuple(occupied)),c)
    def test_native_hns_walking_friendship(self):
        raw=fixture();owner=Identity(b'\xbb'*7+b'\xff',0,(9876).to_bytes(4,'little'))
        _,_,blocks=unpack_record(raw);g=bytearray(blocks['G']);g[9]+=1
        canonical=pack_record(raw[:32],dict(blocks,G=bytes(g)),raw[80:])
        self.assertEqual(hns_restore(raw,hns_project(canonical),owner),canonical)
        g[9]-=2
        lower=pack_record(raw[:32],dict(blocks,G=bytes(g)),raw[80:])
        with self.assertRaises(ValueError):hns_restore(raw,hns_project(lower),owner)
        g[9]+=3;g[4]+=1
        changed=pack_record(raw[:32],dict(blocks,G=bytes(g)),raw[80:])
        with self.assertRaises(ValueError):hns_restore(raw,hns_project(changed),owner)
    def test_native_poison_powder_capacity(self):
        a=struct.pack('<4H4B',33,45,72,77,35,40,15,35)
        fr=starter_pp(a,'od','fr',15)
        self.assertEqual(fr[8:],bytes((35,40,10,35)))
        for mode,maximum in MEGA_FULL.items():
            projected=starter_pp(fr,'fr',mode,15)
            self.assertEqual(projected[8:],bytes((35,40,maximum,35)))
            self.assertEqual(starter_pp(projected,mode,'fr',15),fr)
        with self.assertRaises(ValueError):starter_pp(a,'od','fr',14)
        bad=bytearray(a);bad[11]=36
        with self.assertRaises(ValueError):starter_pp(bytes(bad),'od','fr',15)
    def test_capacity(self):
        c=dict(origin='firered:pallet:starter',record=fixture().hex(),position=0)
        with self.assertRaises(ValueError):with_local(Roster((fixture(),)*6,(EMPTY,)*420),c)
if __name__=='__main__':unittest.main()
