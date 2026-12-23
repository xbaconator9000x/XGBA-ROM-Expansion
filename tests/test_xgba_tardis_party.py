import sys,struct,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_party import *

def specimen(pid=0):
    h=bytearray(32);struct.pack_into('<II',h,0,pid,0x12345678);h[8:18]=bytes([189,211,200,190,187,203,207,195,198,255]);h[18]=2;h[19]=2;h[20:27]=b'\xbb\xff'+bytes(5);put16(h,30,4)
    g=struct.pack('<HHIBBH',155|(11<<11),0,244,0,77,1|(255<<6));a=struct.pack('<4H4B',33,43,0,0,30,30,0,0);e=bytes((0,1,0,2,0,0,0,0,0,0,0,0));m=struct.pack('<BBHII',0,63,5|(3<<7),sum((i+1)<<(i*5) for i in range(6)),0)
    tail=struct.pack('<IBB7H',0,7,255,20,24,13,12,14,15,10)
    return pack_record(h,dict(G=g,A=a,E=e,M=m),tail)
class Party(unittest.TestCase):
    def test_all_substruct_orders_and_exact_return(self):
        for pid in range(24):
            h=specimen(pid);f=to_fr(h);self.assertNotEqual(f,h);self.assertTrue(common_equal(decode(h,True),decode(f,False)));self.assertEqual(restore_hns(h,f),h)
    def test_reconciles_mutation_and_preserves_source_extension(self):
        h=specimen(23);f=to_fr(h);_,_,blocks=unpack_record(f);g=bytearray(blocks['G']);put32(g,4,250);g[9]=80;a=bytearray(blocks['A']);a[8]=29;e=bytearray(blocks['E']);e[1]=2;m=bytearray(blocks['M']);put32(m,4,(u32(m,4)&~31)|31);blocks.update(G=bytes(g),A=bytes(a),E=bytes(e),M=bytes(m));tail=bytearray(f[80:]);put16(tail,6,19);dest=pack_record(f[:32],blocks,bytes(tail));result=restore_hns(h,dest);q=decode(result,True);self.assertEqual((q.xp,q.pp[0],q.evs[1],q.ivs[0],q.stats[0]),(250,29,2,31,19));self.assertEqual(u16(unpack_record(result)[2]['G'],0)>>11,11);self.assertTrue(common_equal(q,decode(dest,False)))
    def test_refuses_bad_checksum_and_unsupported_held_or_species(self):
        h=specimen();bad=bytearray(h);bad[33]^=1
        with self.assertRaisesRegex(ValueError,'checksum'):to_fr(bad)
        for offset,value in [(0,154|(11<<11)),(2,100)]:
            _,_,blocks=unpack_record(h);g=bytearray(blocks['G']);put16(g,offset,value);blocks['G']=bytes(g)
            with self.assertRaisesRegex(ValueError,'Unreviewed'):to_fr(pack_record(h[:32],blocks,h[80:]))
    def test_refuses_unreviewed_identity_and_ability(self):
        h=specimen();f=to_fr(h);_,_,blocks=unpack_record(f);header=bytearray(f[:32]);header[20]=190
        with self.assertRaisesRegex(ValueError,'identity|ot_name'):restore_hns(h,pack_record(header,blocks,f[80:]))
        _,_,blocks=unpack_record(h);m=bytearray(blocks['M']);put32(m,8,2<<29);blocks['M']=bytes(m)
        with self.assertRaisesRegex(ValueError,'Unreviewed'):to_fr(pack_record(h[:32],blocks,h[80:]))
if __name__=='__main__':unittest.main()
