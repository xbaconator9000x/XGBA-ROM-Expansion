import os
import struct
import unittest
from pathlib import Path
from xgba_ghost_foreign_flamethrower import *

class LearnedMove(unittest.TestCase):
    def setUp(self):
        names=('GHOST','RR','MOUNT','TM_STAGED','TM_TAUGHT','ROUTE','SAVE','BEFORE','AFTER','COLD')
        paths=[os.environ.get('XGBA_R77_'+n) for n in names]
        if not all(paths):self.skipTest('owner private exact R77 native receipts required')
        self.data=[Path(p).read_bytes() for p in paths]

    def test_actual_native_mapping_and_projection(self):
        ghost,rr,mount,*_=self.data
        mapped=mapping(ghost,rr,mount)
        self.assertEqual((mapped['source'],mapped['destination'],mapped['power'],mapped['pp']),(MOVE_REF,GG_REF,90,15))
        staged=stage(*self.data[:6])
        self.assertEqual(digest(staged),'ee447abd90cf39245d8b746d3215130d790289a962974f9fb7f012b21335ad4e')
        self.assertEqual(unpack_record(cards(staged,FR_LAYOUT)[2][0])[2]['A'][4:11],bytes((53,0,0,0,35,30,15)))

    def test_actual_native_battle_save_cold_and_origin_return(self):
        proof=verify_native_save(*self.data)
        self.assertEqual((proof['opponent_hp_before'],proof['opponent_hp_after'],proof['pp_before'],proof['pp_after'],proof['xp_before'],proof['xp_after']),(16,0,15,14,186,222))
        result=return_project(*self.data)
        self.assertEqual(digest(result),'063ce710b0294f218fa9e2030bedf5e0e3a349e7c71b0b8603daaf254cf3a660')
        g,_,a=cards(result,RR_LAYOUT)
        self.assertEqual((g,u32(a[0],36),a[0][54]),(6,222,14))
        self.assertEqual(a[0][44:50],struct.pack('<3H',33,43,53))
        if os.environ.get('XGBA_R77_RR_COLD'):
            cold=Path(os.environ['XGBA_R77_RR_COLD']).read_bytes()
            self.assertEqual(cold[0x24284:0x24284+600],b''.join(a))

    def test_fail_closed_exact_original_and_native_reads(self):
        # Each donor and initial save is pinned. Native battle, normal save
        # and cold RAM must show the recorded learned-move outcome.
        for i in range(10):
            d=self.data.copy()
            q=bytearray(d[i]);offset={7:BATTLE_RAM+38,8:BATTLE_RAM+88+40,9:GG_PARTY+48}.get(i,0)
            q[offset]^=1;d[i]=bytes(q)
            with self.subTest(i=i),self.assertRaises(ValueError):verify_native_save(*d)
        with self.assertRaises(ValueError):verify_battle(self.data[7],self.data[7])
        with self.assertRaises(ValueError):stage(*self.data[:5],self.data[6])
if __name__=='__main__':unittest.main()
