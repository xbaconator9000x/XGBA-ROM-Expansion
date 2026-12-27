"""Regression guard for the native Ghost Grey empty-move PP representation."""
import struct
import unittest

from xgba_ghost_foreign_bulbasaur import canonical_move_pp


class OpeningThreePpTest(unittest.TestCase):
    def test_only_empty_move_pp_is_normalized(self):
        actual = struct.pack("<4H4B", 355, 45, 0, 0, 17, 39, 35, 0)
        expected = struct.pack("<4H4B", 355, 45, 0, 0, 17, 39, 0, 0)
        self.assertEqual(canonical_move_pp(actual), expected)
        self.assertEqual(canonical_move_pp(expected), expected)

    def test_unknown_empty_slot_pp_refuses(self):
        actual = struct.pack("<4H4B", 355, 45, 0, 0, 17, 39, 21, 0)
        with self.assertRaises(Exception):
            canonical_move_pp(actual)
