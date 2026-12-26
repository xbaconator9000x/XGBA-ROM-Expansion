import struct,unittest
from xgba_tardis_fr_wild_custody import *
from xgba_tardis_hoenn_roster import pack_record,validate_mon
from xgba_tardis_shared_potion import Identity
def card(pid=1234,ot=9876,met=101):
    header=bytearray(32);struct.pack_into('<II',header,0,pid,ot)
    header[8:18]=bytes([188,255])+bytes(8);header[18:20]=b'\x02\x02';header[20:27]=bytes([187])*7
    return pack_record(header,dict(G=struct.pack('<HHIBBH',16,0,57,0,70,0),A=struct.pack('<4H4B',33,0,0,0,35,0,0,0),E=bytes(12),M=struct.pack('<BBHII',0,met,3|4<<7|4<<11,0,0)),b'')
class WildCustodyTest(unittest.TestCase):
    def test_box(self):
        c={'origin':'firered:route1:pidgey','record':card().hex(),'slot':2}
        r=Roster((),(EMPTY,)*420);q=project(r,c,'hns');f=project(r,c,'fr')
        self.assertEqual(q.boxes[2],hns_project(card()));self.assertEqual(f.boxes[2],card())
        self.assertEqual(validate_mon(q.boxes[2],True,allow_pallet=True),(1234,9876))
        with self.assertRaises(ValueError):validate_mon(q.boxes[2],True)
        self.assertEqual(split(q,c,Identity(b'\xbb'*7+b'\xff',0,(9876).to_bytes(4,'little')),'hns'),(r,c))
    def test_reject(self):
        with self.assertRaises(ValueError):wild_id(card(met=88))
        with self.assertRaises(ValueError):wild_id(card()+bytes(20))
        with self.assertRaises(ValueError):wild_id(card(),Identity(b'\xbb'*7+b'\xff',0,b'\0'*4))
        c=dict(origin='firered:route1:pidgey',record=card().hex(),slot=0)
        with self.assertRaises(ValueError):project(Roster((),(card(),)+(EMPTY,)*419),c,'fr')
if __name__=='__main__':unittest.main()
