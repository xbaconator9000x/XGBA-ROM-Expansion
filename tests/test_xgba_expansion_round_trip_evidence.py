"""Negative cases for the host contract, not native gameplay proof."""
from dataclasses import replace
import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_expansion_round_trip_evidence import Observation, PHASES, verify_round_trip

HOME, DESTINATION = (0, 1), (0, 2)
PAGES = frozenset(("rhh.m.0002.00", "rhh.m.0002.01"))


def fixture(enabled):
    actions = ((), ("fly_menu_confirm",), ("a_button_interact",), ("a_button_interact",),
               ("fly_menu_confirm",), ("save_menu_confirm",), ("title_continue_confirm",))
    return tuple(
        Observation(phase, 1 if i < 6 else 2, i * 120 if i < 6 else 100,
                    DESTINATION if enabled and 1 <= i <= 3 else HOME,
                    int(enabled and i >= 2), enabled and i >= 2, True,
                    hashlib.sha256(phase.encode()).hexdigest(), actions[i],
                    PAGES if enabled and i == 1 else frozenset(), 0,
                    "a" * 64 if i >= 5 else "")
        for i, phase in enumerate(PHASES))


class RoundTripEvidenceTests(unittest.TestCase):
    def verify(self, enabled=None, disabled=None):
        return verify_round_trip(enabled=fixture(True) if enabled is None else enabled,
                                 disabled=fixture(False) if disabled is None else disabled,
                                 home=HOME, destination=DESTINATION, destination_pages=PAGES)

    def test_complete_evidence(self):
        self.assertEqual(self.verify()["reward_count_after_continue"], 1)

    def test_incomplete_or_false_evidence(self):
        cases = (
            (True, 1, {"actions": ()}, "missing measured"),
            (True, 1, {"provider_reads": frozenset((next(iter(PAGES)),))}, "authenticated"),
            (True, 1, {"map_id": HOME}, "destination"),
            (True, 1, {"lcd_sha256": fixture(True)[0].lcd_sha256}, "home LCD"),
            (True, 2, {"player_control": False}, "player control"),
            (True, 2, {"phase": "second_talk"}, "out-of-order"),
            (True, 3, {"item_count": 2}, "duplicate"),
            (True, 3, {"frame": 2}, "frame sequence"),
            (True, 4, {"map_id": DESTINATION}, "original home"),
            (True, 4, {"outstanding_leases": 1}, "lease"),
            (True, 6, {"story_flag": False}, "persistence"),
            (True, 6, {"process": 1}, "fresh process"),
            (True, 6, {"flash_sha256": "b" * 64}, "Flash"),
            (False, 2, {"item_count": 1}, "Provider-disabled"),
            (False, 1, {"provider_reads": PAGES}, "Provider-disabled"),
            (False, 1, {"map_id": DESTINATION}, "Provider-disabled"),
        )
        for enabled, index, defect, message in cases:
            with self.subTest(defect=defect):
                data = list(fixture(enabled))
                data[index] = replace(data[index], **defect)
                with self.assertRaisesRegex(AssertionError, message):
                    self.verify(**{"enabled" if enabled else "disabled": tuple(data)})
