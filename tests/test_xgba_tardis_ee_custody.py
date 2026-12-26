import unittest,struct
from xgba_tardis_shared_transition import *
from xgba_tardis_shared_potion import Identity
from xgba_tardis_ee_custody import treecko_id,validate_custody,split_native,with_local
from test_xgba_tardis_fr_custody import fixture as bulbasaur
from test_xgba_tardis_fr_ee_custody import first_hns,ee_blank_fixture
from test_xgba_tardis_fr_shared import frblank

def treecko(pid=9876,ot=int.from_bytes(b'ABCD','little')):
    header=bytearray(32);struct.pack_into('<II',header,0,pid,ot)
    header[8:18]=bytes([206,230,217,217,215,223,255,0,0,0]);header[18:20]=b'\x02\x02';header[20:27]=bytes([187])*7
    return pack_record(header,dict(G=struct.pack('<HHIBBH',252|13<<11,0,135,0,70,0xc1),A=struct.pack('<4H4B',1,43,633,0,35,30,40,0),E=bytes([0,1,0,0,0,0])+bytes(6),M=struct.pack('<BBHII',0,16,5|3<<7,0x12345678,0)),struct.pack('<IBB7H',0,5,255,19,19,10,11,9,11,10))

class NativeTreeckoCustody(unittest.TestCase):
    def test_escape_return_exact(self):
        h=first_hns();f,doc=stage(None,'heart-soul','firered',1,h,frblank());b=bulbasaur(ot=int.from_bytes(b'ABCD','little'))
        f=write_fr(f,Roster((b,),(EMPTY,)*420));e,doc=stage(doc,'firered','emerald',2,f,ee_blank_fixture());old=read_roster(e,'ee')
        mon=treecko();e=modern_write_roster(e,'ee',old,Roster((mon,*old.party),old.boxes))
        fr,doc=stage(doc,'emerald','firered',3,e,f)
        self.assertEqual(read_roster(fr,'fr').party,(b,));self.assertEqual(fr,f);self.assertEqual(len(global_ids(doc)),2)
        self.assertEqual(bytes.fromhex(doc['emerald_custody']['record']),mon)
        re,doc=stage(doc,'firered','emerald',4,fr,e);self.assertEqual(re,e);self.assertEqual(read_roster(re,'ee').party,(mon,*old.party));self.assertEqual(len(global_ids(doc)),2)
    def test_sole_unsupported_refuses(self):
        h=first_hns();e,doc=stage(None,'heart-soul','emerald',1,h,ee_blank_fixture());e=modern_write_roster(e,'ee',read_roster(e,'ee'),Roster((treecko(),),(EMPTY,)*420))
        with self.assertRaisesRegex(ValueError,'no compatible party'):stage(doc,'emerald','heart-soul',2,e,h)
    def test_unknown_and_duplicate(self):
        m=treecko();owner=Identity(b'\xbb'*7+b'\xff',0,b'ABCD');r=Roster((m,),(EMPTY,)*420);_,c=split_native(r,None,owner)
        self.assertEqual(validate_custody(c)[1],m)
        with self.assertRaises(ValueError):split_native(Roster((m,m),r.boxes),None,owner)
        with self.assertRaises(ValueError):split_native(Roster((),r.boxes),c,owner)
        with self.assertRaises(ValueError):with_local(r,c)
        for k,n,x in [('G',2,1),('G',10,0x81),('M',1,17),('M',8,0x20),('A',4,2)]:
            _,_,b=unpack_record(m);v=bytearray(b[k]);v[n]=x;b[k]=bytes(v)
            with self.assertRaises(ValueError):treecko_id(pack_record(m[:32],b,m[80:]),owner)
        with self.assertRaises(ValueError):treecko_id(m,Identity(owner.name,0,b'xxxx'))
    def test_preserve_mutations(self):
        m=treecko();owner=Identity(b'\xbb'*7+b'\xff',0,b'ABCD');r=Roster((m,),(EMPTY,)*420);_,c=split_native(r,None,owner)
        _,_,b=unpack_record(m);g=bytearray(b['G']);put32(g,4,140);g[9]=71;b['G']=bytes(g);a=bytearray(b['A']);a[8]-=1;b['A']=bytes(a)
        changed=pack_record(m[:32],b,m[80:]);_,c=split_native(Roster((changed,),r.boxes),c,owner);self.assertEqual(validate_custody(c)[1],changed)
        with self.assertRaises(ValueError):split_native(r,c,owner)
    def test_exact_box_preserves_full_payload(self):
        m=treecko();owner=Identity(b'\xbb'*7+b'\xff',0,b'ABCD');r=Roster((m,),(EMPTY,)*420);_,c=split_native(r,None,owner)
        boxes=list(r.boxes);boxes[49]=m[:80];remaining,c=split_native(Roster((),tuple(boxes)),c,owner);self.assertTrue(c['boxed']);self.assertEqual(validate_custody(c)[1],m);self.assertEqual(with_local(remaining,c).boxes[49],m[:80])

if __name__=='__main__':unittest.main()
