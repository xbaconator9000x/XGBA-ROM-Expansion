import unittest
from xgba_tardis_r35_tm_guard import *

class ResidentTMGuard(unittest.TestCase):
    def setUp(self):
        self.fr0 = (b'unchanged FR', OLD, (FR_TM35, ('items',13,1)))
        self.fr1 = (b'unchanged FR', TAUGHT, (('items',13,1),))
        self.h0 = (b'unchanged H&S', OLD, (HNS_FLAMETHROWER, ('items',28,1)))
        self.h1 = (b'unchanged H&S', TAUGHT, (('items',28,1),))

    def test_native_transition_shape(self):
        verify_semantics(self.fr0,self.fr1,self.h0,self.h1)

    def test_refuses_retained_duplicated_or_wrong_entitlement(self):
        for wrong in ((FR_TM35,), (('machines',616,1),), (), (('items',13,2),)):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                verify_semantics(self.fr0,(*self.fr1[:2],wrong),self.h0,self.h1)
        with self.assertRaises(ValueError):
            verify_semantics(self.fr0,self.fr1,(*self.h0[:2],self.h0[2]+(HNS_FLAMETHROWER,)),self.h1)

    def test_refuses_other_move_pp_or_identity_changes(self):
        for wrong in (OLD, ((33,32),(43,30),(53,16),(0,0)), ((33,31),*TAUGHT[1:])):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                verify_semantics(self.fr0,self.fr1,self.h0,(self.h1[0],wrong,self.h1[2]))
        with self.assertRaises(ValueError):
            verify_semantics(self.fr0,self.fr1,self.h0,(b'changed OT',*self.h1[1:]))

    def test_exact_native_byte_boundary(self):
        before = bytes(131072)
        after = bytearray(before)
        after[100],after[900],after[1000] = 1,2,3
        allowed=((100,200),(900,950),((1000,1002),))
        self.assertEqual(verify_flash_delta(before,after,*allowed),{100,900,1000})
        for i in (99,200,699,899,950,1002,131071):
            with self.subTest(i=i), self.assertRaises(ValueError):
                after[i]=1
                try: verify_flash_delta(before,after,*allowed)
                finally: after[i]=0
        with self.assertRaises(ValueError):
            verify_flash_delta(before,before,*allowed)
        with self.assertRaises(ValueError):
            verify_flash_delta(before,after,(100,200),(190,950),((1000,1002),))

if __name__ == '__main__':
    unittest.main()
