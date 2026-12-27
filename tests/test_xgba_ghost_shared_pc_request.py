import unittest
from types import SimpleNamespace
from xgba_ghost_shared_pc_request import PROFILE,resolve
from xgba_shared_pc_rr_ghost import GG,profiles
from xgba_rr_shared_pc_numeric import TOKEN_BASE,NUM_MAGIC,NEXT,PREVIOUS,number_script
from xgba_ghost_shared_pc_numeric import MENU_COUNT
from xgba_rr_shared_pc_menu import BASE,FREE
class GhostPC(unittest.TestCase):
    def test_scoped_ghost_profile_not_global_replacement(self):
        self.assertEqual((PROFILE.world,PROFILE.slots,PROFILE.width,PROFILE.reserved_end),(GG,30,80,33604))
        self.assertEqual(profiles()[GG].slots,420)
    def test_ghost_numeric_bounds(self):
        s=SimpleNamespace(active=GG,boxes=120,cache=lambda w:SimpleNamespace(page=110))
        self.assertEqual(resolve(s,TOKEN_BASE+111,NUM_MAGIC),110)
        self.assertEqual(resolve(s,NEXT,NUM_MAGIC),111)
        self.assertEqual(resolve(s,PREVIOUS,NUM_MAGIC),109)
        for t in [TOKEN_BASE,TOKEN_BASE+121,TOKEN_BASE+1000]:
            with self.assertRaisesRegex(ValueError,'capacity'):resolve(s,t,NUM_MAGIC)
        with self.assertRaisesRegex(ValueError,'magic'):resolve(s,TOKEN_BASE+1,0)
    def test_menu_count_relative_to_game(self):
        rr,_=number_script(BASE+FREE)
        gg,_=number_script(BASE+FREE,MENU_COUNT)
        self.assertNotEqual(rr,gg)
        self.assertEqual(len(rr),len(gg))
