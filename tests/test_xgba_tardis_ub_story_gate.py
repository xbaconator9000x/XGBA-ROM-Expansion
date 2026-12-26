"""Synthetic guard unit tests only. Actual native escape witness is separate."""
import unittest,struct
from test_xgba_tardis_ub_shared import ubfixture
from xgba_tardis_unbound_bag_witness import banks,checksum,LAYOUT
from xgba_tardis_ub_story_gate import escape_checkpoint
class Gate(unittest.TestCase):
    def fixture(self,escaped,group,mapid,x,y):
        raw=bytearray(ubfixture());_,s=banks(raw)
        struct.pack_into('<hhBB',raw,s[1],x,y,group,mapid)
        if escaped:raw[s[2]+0xf]|=2 # synthetic test only, never production
        for i in (1,2):struct.pack_into('<H',raw,s[i]+0xff6,checksum(raw[s[i]:s[i]+LAYOUT[i][1]]))
        return bytes(raw)
    def test_before(self):
        raw=self.fixture(False,4,10,3,4);self.assertEqual(escape_checkpoint(raw),(False,(4,10,3,4),1))
        with self.assertRaises(ValueError):escape_checkpoint(self.fixture(False,3,66,25,12))
    def test_after(self):
        raw=self.fixture(True,3,66,25,12);self.assertEqual(escape_checkpoint(raw),(True,(3,66,25,12),1))
        with self.assertRaises(ValueError):escape_checkpoint(self.fixture(True,4,10,3,4))
        with self.assertRaises(ValueError):escape_checkpoint(self.fixture(True,3,66,8,6))
    def test_no_open_flag_mutation(self):
        raw=self.fixture(True,3,66,8,6);self.assertEqual(escape_checkpoint(raw,require_door=False),(True,(3,66,8,6),1))
if __name__=='__main__':unittest.main()
