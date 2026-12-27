import unittest
from types import SimpleNamespace
from xgba_rr_shared_pc_numeric import *
from xgba_rr_shared_pc_numeric_request import resolve_page
from xgba_rr_shared_pc_named import box_name,DEFAULT_NAME
from xgba_shared_pc_rr_ghost import RR
class Numeric(unittest.TestCase):
    def store(self,capacity,current):
        return SimpleNamespace(active=RR,boxes=capacity,cache=lambda w:SimpleNamespace(page=current))
    def test_all_1000_explicit_indices(self):
        s=self.store(1000,0)
        for n in range(1,1001):self.assertEqual(resolve_page(s,TOKEN_BASE+n,NUM_MAGIC),n-1)
        for n in (0,1001):
            with self.assertRaises(ValueError):resolve_page(s,TOKEN_BASE+n,NUM_MAGIC)
    def test_bounds_next_previous_and_wrong_magic(self):
        s=self.store(120,110)
        self.assertEqual(resolve_page(s,NEXT,NUM_MAGIC),111)
        self.assertEqual(resolve_page(s,PREVIOUS,NUM_MAGIC),109)
        for st,token,magic in [(self.store(120,119),NEXT,NUM_MAGIC),(self.store(120,0),PREVIOUS,NUM_MAGIC),
                              (s,TOKEN_BASE+121,NUM_MAGIC),(s,TOKEN_BASE+1,0)]:
            with self.assertRaises(ValueError):resolve_page(st,token,magic)
    def test_name_projection_encoding(self):
        self.assertEqual(box_name(0),DEFAULT_NAME)
        self.assertEqual(box_name(110),bytes.fromhex('bce3eca2a2a2ff0000'))
        self.assertEqual(box_name(999),bytes.fromhex('bce3eca2a1a1a1ff00'))
        with self.assertRaises(ValueError):box_name(1000)
    def test_constant_native_menu_count(self):
        b,l=number_script(BASE+FREE)
        self.assertEqual([len(row) for row in MENUS],[3,5,6,6])
        self.assertLess(len(b),3000)
        self.assertEqual(len([k for k in l if k.startswith('digit')]),10)
