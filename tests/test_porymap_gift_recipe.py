import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_porymap_gift_recipe import ALTERNATE, DEFAULT, gift_bytes

class GiftRecipeTest(unittest.TestCase):
    def test_native_binary_is_fixed_bounded_and_distinct(self):
        bush,coast = map(gift_bytes,(DEFAULT,ALTERNATE))
        self.assertEqual((len(bush),len(coast)),(72,72))
        self.assertEqual(bush[:8], b"CQ1\0\x08\x01\0\0")
        self.assertEqual(coast[:8], b"CQ1\0\x02\x01\0\0")
        self.assertNotEqual(bush[8:],coast[8:])
        for page in (bush,coast):
            for line in (page[8:40],page[40:72]):
                chars,zero = line.split(b"\xff")
                self.assertTrue(chars)
                self.assertEqual(set(zero),{0})

    def test_refuses_executable_tokens_and_unapproved_items(self):
        for patch in [{"dialogue":["{PLAYER}","One gift."]},
                      {"dialogue":["\nGreen text","Cedar."]},
                      {"dialogue":["X"*31,"Cedar."]},
                      {"dialogue":[" Cedar.","Cedar."]},
                      {"item":"ITEM_MASTER_BALL"},{"count":True},{"schema":99},{"scripts":"data"}]:
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                gift_bytes({**DEFAULT,**patch})

if __name__=="__main__":
    unittest.main()
