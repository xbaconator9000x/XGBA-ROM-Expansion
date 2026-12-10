"""Fail-closed contract of the integrated native session verifier (host only)."""
import copy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "integration/mgba"), str(ROOT / "tests")]

import xgba_expansion_native_acceptance as acc


def good():
    flash = {"cold_layout": 3, "cold_map": [0, 9], "cold_field_flags": "0000abcd",
             "cold_party_fingerprint": "00112233", "write_layout": 3, "write_map": [0, 9],
             "write_field_flags": "0000abcd", "write_party_fingerprint": "00112233",
             "cold_provider_reads": {"rhh.m.0003.00": 2, "rhh.p.0003.00": 1}}
    off = dict(flash, cold_provider_reads={})
    entries = [{"id": "rhh.m.0003.00", "length": 4, "sha256": "a" * 64},
               {"id": "rhh.trainer.0001", "length": 2048, "sha256": "b" * 64}]
    return dict(
        flash_results={"enabled": flash, "disabled": off},
        cache_tokens={m: {"town_hash": "11111111"} for m in ("enabled", "disabled")},
        churn_tokens={m: {"route_hash": "22222222"} for m in ("enabled", "disabled")},
        page_entries=entries, rebuilt_digest=acc.provider_digest(list(reversed(entries))),
        source_clean_after=True, published=[])


class IntegratedSessionTests(unittest.TestCase):
    def test_accepts_consistent_session(self):
        self.assertEqual(acc.verify_integrated_session(**good())["layout"], 3)

    def reject(self, mutate, text):
        args = copy.deepcopy(good())
        mutate(args)
        with self.assertRaisesRegex(AssertionError, text):
            acc.verify_integrated_session(**args)

    def test_rejects_failed_resource_and_corrupted_provider_paths(self):
        self.reject(lambda a: a["flash_results"].pop("disabled"), "enabled and disabled")
        self.reject(lambda a: a["flash_results"]["enabled"]["cold_provider_reads"].clear(),
                    "retained original map")
        self.reject(lambda a: a["page_entries"][0].update(sha256="c" * 64),
                    "deterministic")
        self.reject(lambda a: a["page_entries"].append(dict(a["page_entries"][0])),
                    "duplicate")
        self.reject(lambda a: a.update(rebuilt_digest="0" * 64), "deterministic")

    def test_allows_independent_modes_with_different_saved_progress(self):
        args = good()
        args["flash_results"]["disabled"].update(cold_field_flags="1", write_field_flags="1")
        self.assertEqual(acc.verify_integrated_session(**args)["layout"], 3)

    def test_rejects_saved_state_lost_across_cold_continue(self):
        self.reject(lambda a: a["flash_results"]["enabled"].update(cold_field_flags="1"), "saved state")
        self.reject(lambda a: a["flash_results"]["disabled"].update(cold_party_fingerprint="1"), "saved state")

    def test_rejects_map_id_drift_unrestored_source_and_publication(self):
        self.reject(lambda a: a["flash_results"]["disabled"].update(cold_layout=4), "map IDs")
        self.reject(lambda a: a["flash_results"]["disabled"].update(cold_map=[1, 1]), "map IDs")
        self.reject(lambda a: a.update(source_clean_after=False), "restored")
        self.reject(lambda a: a.update(published=["pokeemerald.gba"]), "published")
        self.reject(lambda a: a["cache_tokens"]["disabled"].update(town_hash="9"), "grids differ")


if __name__ == "__main__":
    unittest.main()
