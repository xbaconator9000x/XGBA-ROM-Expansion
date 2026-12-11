"""Host-side checks of the ELF bindings, not emulator proof."""
import sys
from pathlib import Path
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "tools")]
from xgba_expansion_native_acceptance import ROCKET_FLY_WITNESSES, rocket_fly_addresses


class RocketFlyWitnessTests(unittest.TestCase):
    def test_order_and_alignment(self):
        addresses = tuple(0x02001000 + 4*i for i in range(len(ROCKET_FLY_WITNESSES)))
        rows = [f"{a:08x} B {n}" for a, n in zip(addresses, ROCKET_FLY_WITNESSES)]
        self.assertEqual(rocket_fly_addresses("\n".join(reversed(rows))), addresses)
        for issue in (rows[1:],
                      rows + rows[:1],
                      [rows[0].replace("02001000", "08001000"), *rows[1:]],
                      [rows[0].replace("02001000", "02001001"), *rows[1:]],
                      [rows[0].replace("02001000", "02001004"), *rows[1:]]):
            with self.subTest(issue=issue), self.assertRaises(AssertionError):
                rocket_fly_addresses("\n".join(issue))
