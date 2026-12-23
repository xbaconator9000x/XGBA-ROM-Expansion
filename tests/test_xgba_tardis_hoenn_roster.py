import os,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_hoenn_roster import *
from xgba_tardis_shared_potion import checksum
def mkmon():
    header=bytearray(32);struct.pack_into('<II',header,0,25,73);header[8:18]=b'\xbd\xff'+bytes(8);header[18:20]=b'\x02\x02';header[20:27]=b'\xbb\xff'+bytes(5)
    blocks={'G':struct.pack('<HHIBBH',155|(11<<11),0,100,0,50,1),'A':struct.pack('<4H4B',33,43,0,0,30,30,0,0),'E':bytes(12),'M':b'\x00\x3f'+bytes(10)}
    tail=struct.pack('<IBB7H',0,7,255,24,24,10,10,10,10,10)
    return pack_record(header,blocks,tail)
def fixture(mode,mon):
    layout,count,party=SCHEMAS[mode];out=bytearray(131072)
    for i in range(14):
        off=4096*i;struct.pack_into('<HHII',out,off+0xff4,i,0,0x08012025,1)
        if i==1:out[off+count]=1;out[off+party:off+party+100]=mon
        if i==13:out[off+1870:off+1874]=b'KEEP'
        struct.pack_into('<H',out,off+0xff6,checksum(out[off:off+layout[i][1]]))
    return bytes(out)
class RosterTest(unittest.TestCase):
    def test_six_plus_three_across_sector_end(self):
        for mode in SCHEMAS:
            f=fixture(mode,mkmon());r=read_roster(f,mode);new=fictional_roster(r);out=write_roster(f,mode,r,new)
            self.assertEqual(read_roster(out,mode),new);self.assertEqual(validate_roster(new),9)
            self.assertEqual(out[13*4096+1870:13*4096+1874],b'KEEP')
            self.assertEqual(write_roster(out,mode,new,r),f)
    def test_duplicate_and_stale_rejected(self):
        f=fixture('hns',mkmon());r=read_roster(f,'hns');new=fictional_roster(r)
        with self.assertRaises(ValueError):write_roster(f,'hns',new,r)
        with self.assertRaises(ValueError):validate_roster(Roster((r.party[0],r.party[0]),r.boxes))
        boxes=list(r.boxes);boxes[0]=r.party[0][:80]
        with self.assertRaises(ValueError):validate_roster(Roster(r.party,tuple(boxes)))
    def test_bad_box_checksum_rejected(self):
        f=fixture('ee',mkmon());r=read_roster(f,'ee');n=fictional_roster(r);b=list(n.boxes);x=bytearray(b[49]);x[40]^=1;b[49]=bytes(x)
        with self.assertRaises(ValueError):validate_roster(Roster(n.party,tuple(b)))
    def test_unreviewed_fusion_and_differently_numbered_move_rejected(self):
        f=bytearray(fixture('ee',mkmon()));layout=EE_LAYOUT;off=13*4096;f[off+2000]=1
        struct.pack_into('<H',f,off+0xff6,checksum(f[off:off+layout[13][1]]))
        with self.assertRaises(ValueError):read_roster(f,'ee')
        mon=mkmon();_,_,blocks=unpack_record(mon);a=bytearray(blocks['A']);put16(a,0,999);blocks['A']=bytes(a)
        with self.assertRaises(ValueError):validate_mon(pack_record(mon[:32],blocks,mon[80:]))
    def test_semantic_location_not_false_meteor_falls(self):
        original=fictional_roster(read_roster(fixture('hns',mkmon()),'hns'))
        dest=project_ee(original)
        self.assertTrue(all(met_location(m)==EE_FOREIGN_MET for m in (*dest.party,*dest.boxes) if m!=bytes(80)))
        self.assertEqual(restore_johto_origins(original,dest),original)
        with self.assertRaises(ValueError):restore_johto_origins(original,original)
        with self.assertRaises(ValueError):project_ee(dest)
if __name__=='__main__':unittest.main()
