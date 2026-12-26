"""Synthetic native save field regression. No ROM/Flash payloads."""
import unittest,struct
from xgba_tardis_shared_potion import FR_LAYOUT,SIG,checked_sections
from xgba_tardis_fr_roster import check_crc
from xgba_tardis_fr_avatar_save import retarget,OBJECT,GFX
class Avatar(unittest.TestCase):
    def fixture(self):
        out=bytearray(b'\xff'*131072);s={}
        for i,(_,n) in enumerate(FR_LAYOUT):
            at=i*4096;s[i]=at;out[at:at+n]=bytes(n);struct.pack_into('<HHII',out,at+0xff4,i,0,SIG,1)
        out[:8]=b'\xbb\xff'+bytes(6);out[4096+OBJECT:4096+OBJECT+9]=bytes.fromhex('c180010000000b00ff')
        check_crc(out,s,FR_LAYOUT,range(14));return bytes(out)
    def gender(self,b,new):
        _,s=checked_sections(b,FR_LAYOUT);out=bytearray(b);out[s[0]+8]=new;check_crc(out,s,FR_LAYOUT,[0]);return bytes(out)
    def test_both_and_no_other_changes(self):
        male=self.fixture();female=retarget(male,self.gender(male,1))
        self.assertEqual(female[4096+GFX],7);self.assertEqual(retarget(female,self.gender(female,0)),male)
        self.assertEqual(retarget(male,male),male)
    def test_unreviewed_avatar_refused(self):
        male=bytearray(self.fixture());_,s=checked_sections(male,FR_LAYOUT);male[s[1]+GFX]=1;check_crc(male,s,FR_LAYOUT,[1])
        with self.assertRaises(ValueError):retarget(bytes(male),self.gender(male,1))
if __name__=='__main__':unittest.main()
