"""Pure metadata-drift regression. No cartridge, native save or emulator."""
import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from xgba_tardis_machine_bag import (
    HNS_PROTECT_ITEM, HNS_SOURCE_PIN, PROFILE_PATH, Rule, load_profiles, stage,
)


class SourcePinPolicy(unittest.TestCase):
    def setUp(self):
        self.pinned = json.loads(PROFILE_PATH.read_text())
        self.assertEqual(self.pinned["profiles"]["johto"]["pin"], HNS_SOURCE_PIN)

    def load_custom(self, document, **kwargs):
        path = Path("synthetic-source-profile.json")
        with patch.object(Path, "read_text", return_value=json.dumps(document)):
            return load_profiles(path=path, **kwargs)

    def test_custom_exact_metadata_keeps_both_protect_skus_escrowed(self):
        profiles = self.load_custom(self.pinned)
        hns = profiles["johto"]
        self.assertEqual(hns.native[HNS_PROTECT_ITEM],
                         Rule(HNS_PROTECT_ITEM, "tm:PROTECT", "local", True))
        for policy in ("single-use", "reusable"):
            ledger = (("tm:PROTECT", policy, 1),)
            result = stage(hns, ledger)
            self.assertEqual(result.native, ())
            self.assertEqual(result.escrow, ledger)
        self.assertEqual(hns.native[600], Rule(600, "tm:GIGA_DRAIN", "single-use"))
        self.assertEqual(profiles["firered"].native[305],
                         Rule(305, "tm:PROTECT", "single-use"))

    def test_unknown_source_pin_does_not_bypass_protect_exception(self):
        for pin in ("f" * 40, "", "different-unreviewed-source"):
            with self.subTest(pin=pin):
                changed = copy.deepcopy(self.pinned)
                changed["profiles"]["johto"]["pin"] = pin
                with self.assertRaisesRegex(ValueError, "Unreviewed H&S TM source pin"):
                    self.load_custom(changed)
                with self.assertRaisesRegex(ValueError, "Unreviewed H&S TM source pin"):
                    self.load_custom(changed, native_hns_rom=b"not a cartridge")

    def test_exact_pin_cannot_disguise_changed_protect_identity(self):
        for change in ("missing", "wrong-policy", "extra-reusable-alias",
                       "extra-local-alias"):
            with self.subTest(change=change):
                altered = copy.deepcopy(self.pinned)
                rules = altered["profiles"]["johto"]["rules"]
                row = next(i for i, r in enumerate(rules) if r[1] == "tm:PROTECT")
                if change == "missing":
                    del rules[row]
                elif change == "wrong-policy":
                    rules[row][2] = "reusable"
                elif change == "extra-reusable-alias":
                    rules.append([65535, "tm:PROTECT", "reusable", False])
                else:
                    rules.append([65535, "tm:PROTECT", "local", True])
                with self.assertRaisesRegex(ValueError, "H&S TM17 source identity drift"):
                    self.load_custom(altered)


if __name__ == "__main__":
    unittest.main()
