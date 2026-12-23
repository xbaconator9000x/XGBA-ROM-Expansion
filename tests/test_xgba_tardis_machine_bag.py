import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_tardis_machine_bag import Profile, Rule, decode, load_profiles, stage, reconcile


class MachineBagTests(unittest.TestCase):
    def setUp(self):
        profiles = load_profiles()
        self.fr, self.hns, self.ee = (profiles[k] for k in ("firered", "johto", "hoenn"))

    def test_source_derived_machine_counts_and_actual_conflict(self):
        def count(p, kind):
            return sum(r.semantic.startswith(kind + ":") for r in p.rules)
        self.assertEqual([(count(p, "tm"), count(p, "hm")) for p in (self.fr, self.hns, self.ee)],
                         [(50, 8), (92, 8), (50, 8)])
        self.assertEqual(self.hns.native[689].semantic, "hm:WHIRLPOOL")
        self.assertEqual(self.ee.native[689].semantic, "hm:DIVE")
        self.assertTrue(self.ee.native[689].local)
        self.assertEqual(self.fr.native[346].semantic, "hm:DIVE")
        self.assertEqual(self.hns.native[632].semantic, "tm:ROOST")
        self.assertNotIn(632, self.ee.native)

    def test_complete_three_campaign_roundtrip_with_escrow_and_debit(self):
        initial = [(28, 5), (605, 2), (632, 3), (689, 1), (713, 1)]
        canonical, local_hns = decode(self.hns, initial)
        fr = stage(self.fr, canonical, [(346, 1), (360, 1)])
        self.assertEqual(fr.native, ((13, 5), (312, 2), (346, 1), (360, 1)))
        self.assertEqual(fr.escrow, (("tm:ROOST", "single-use", 3),))
        # Native player uses one Potion and teaches Thunderbolt once.
        updated, local_fr = reconcile(fr, [(13, 4), (312, 1), (346, 1), (360, 1)])
        ee = stage(self.ee, updated, [(689, 1)])
        self.assertEqual(ee.native, ((28, 4), (605, 1), (689, 1)))
        self.assertEqual(ee.escrow, fr.escrow)
        # Native player teaches remaining Thunderbolt and receives another TM.
        updated, local_ee = reconcile(ee, [(28, 4), (582, 1), (689, 1)])
        home = stage(self.hns, updated, local_hns)
        self.assertEqual(home.native, ((28, 4), (582, 1), (632, 3), (689, 1), (713, 1)))
        self.assertEqual(home.escrow, ())
        self.assertEqual(local_fr, ((346, 1), (360, 1)))
        self.assertEqual(local_ee, ((689, 1),))
        self.assertEqual(reconcile(home, home.native), (updated, local_hns))

    def test_synthetic_different_tm_number_never_changes_move(self):
        a = Profile("a", "test", (Rule(7, "tm:THUNDERBOLT", "single-use"),))
        b = Profile("b", "test", (Rule(7, "tm:FLAMETHROWER", "single-use"), Rule(19, "tm:THUNDERBOLT", "single-use")))
        ledger, _ = decode(a, [(7, 1)])
        p = stage(b, ledger)
        self.assertEqual(p.native, ((19, 1),))
        self.assertEqual(reconcile(p, [(19, 1)])[0], ledger)

    def test_policy_mismatch_escrows_both_directions(self):
        a = Profile("consumed", "test", (Rule(7, "tm:THUNDERBOLT", "single-use"),))
        b = Profile("permanent", "test", (Rule(99, "tm:THUNDERBOLT", "reusable"),))
        for source, dest, id_ in [(a, b, 7), (b, a, 99)]:
            ledger, _ = decode(source, [(id_, 1)])
            p = stage(dest, ledger)
            self.assertEqual(p.native, ())
            self.assertEqual(p.escrow, ledger)
            self.assertEqual(stage(source, reconcile(p, [])[0]).native, ((id_, 1),))
        old, _ = decode(a, [(7, 2)])
        out = stage(b, old)
        new, _ = reconcile(out, [(99, 1)])
        self.assertEqual(new, (("tm:THUNDERBOLT", "reusable", 1), ("tm:THUNDERBOLT", "single-use", 2)))
        self.assertEqual(stage(a, new).native, ((7, 2),))

    def test_refuse_unknown_duplicate_invalid_and_capacity(self):
        for slots in [[(632, 1)], [(13, 1), (13, 1)], [(13, 0)], [(13, True)], [(13, 65536)], [(65535, 1)]]:
            with self.subTest(slots=slots), self.assertRaises(ValueError):
                decode(self.fr, slots)
        with self.assertRaisesRegex(ValueError, "Shared entries"):
            stage(self.fr, (), [(13, 1)])
        ledger, _ = decode(self.fr, [(13, 1), (312, 1)])
        with self.assertRaisesRegex(ValueError, "capacity"):
            stage(self.hns, ledger, capacity=1)
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            reconcile(stage(self.fr, ledger), [(632, 1)])
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            Profile("bad", "test", (Rule(1, "tm:FOO", "single-use"), Rule(1, "tm:BAR", "single-use")))

    def test_cli_reports_escrow_and_never_writes_a_native_save(self):
        tool = Path(__file__).resolve().parents[1] / "tools/xgba_tardis_machine_bag.py"
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.json"
            data = json.dumps({"source": [[605, 1], [632, 1], [689, 1]], "destination_local": [[689, 1]]})
            fixture.write_text(data)
            out = json.loads(subprocess.check_output([sys.executable, str(tool), "johto", "hoenn", str(fixture)]))
            self.assertEqual(out["destination_native"], [[605, 1], [689, 1]])
            self.assertEqual(out["escrow"], [["tm:ROOST", "single-use", 1]])
            self.assertEqual(out["source_local"], [[689, 1]])
            self.assertFalse(out["native_save_written"])
            self.assertEqual(fixture.read_text(), data)
            self.assertEqual(list(Path(directory).iterdir()), [fixture])

    @unittest.skipUnless(all(os.getenv(k) for k in ("TARDIS_FR_SOURCE", "TARDIS_HNS_SOURCE", "TARDIS_EE_SOURCE")),
                         "Pinned source checkouts are optional")
    def test_regenerate_exact_profiles_from_pinned_source(self):
        root = Path(__file__).resolve().parents[1]
        args = [sys.executable, str(root / "tools/xgba_tardis_machine_profiles.py")]
        args.extend(os.environ[k] for k in ("TARDIS_FR_SOURCE", "TARDIS_HNS_SOURCE", "TARDIS_EE_SOURCE"))
        args.append("--check")
        self.assertIn("PASS source-derived machine profiles", subprocess.check_output(args, text=True))


if __name__ == "__main__":
    unittest.main()
