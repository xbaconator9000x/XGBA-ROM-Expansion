import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import xgba_campaign_save as x


class CampaignSaveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "campaign.json"
        self.save = x.new_save()
        x.commit(self.path, self.save)

    def fly(self, campaign, town=None, **kwargs):
        self.save = x.transfer(
            self.path, self.save, campaign, town or x.ARRIVAL[campaign],
            preflight=kwargs.pop("preflight", lambda *_: True), **kwargs,
        )

    def fresh(self):
        return json.loads(subprocess.check_output(
            [sys.executable, "-B", "-c",
             "import json,sys,xgba_campaign_save as x; print(json.dumps(x.load(sys.argv[1])))",
             str(self.path)], env={**os.environ, "PYTHONPATH": str(TOOLS)}))

    def test_four_campaign_round_trip_with_full_party(self):
        for i in range(6):
            x.receive(self.save, {"id": f"starter-team-{i}", "species": "species:meowth",
                                  "hp": 18 + i, "moves": ["move:scratch"]})
        self.save["player"]["money"] = 1000
        self.save["campaigns"]["rocket"]["flags"].append("trainer:1")
        self.save["campaigns"]["rocket"]["quest_items"]["key:1"] = 1
        for world, species in [("hoenn", "treecko"), ("johto", "cyndaquil"), ("firered", "squirtle")]:
            self.fly(world)
            local = self.save["campaigns"][world]
            self.assertEqual(local["flags"], [])
            self.assertEqual(local["quest_items"], {})
            self.assertEqual(local["badges"], [])
            x.receive(self.save, {"id": world + ":mon", "species": "species:" + species}, starter=True)
            local["flags"].append("trainer:1")
            self.save["player"]["bag"]["item:potion"] = self.save["player"]["bag"].get("item:potion", 0) + 1
            self.assertEqual(self.save["campaigns"]["rocket"]["flags"], ["trainer:1"])
        self.fly("rocket")
        actual = self.fresh()
        self.assertEqual(actual, self.save)
        self.assertEqual([m["hp"] for m in actual["player"]["party"]], list(range(18, 24)))
        self.assertEqual(len(actual["player"]["boxes"]), 3)
        self.assertEqual(len(actual["player"]["caught"]), 4)
        self.assertEqual(actual["player"]["bag"], {"item:potion": 3})
        self.assertEqual(actual["player"]["money"], 1000)
        for world in x.ORDER[1:]:
            self.assertEqual(actual["campaigns"][world]["flags"], ["starter", "trainer:1"])

    def test_map_page_wrap_and_visited_town_gate(self):
        self.assertEqual(x.page("rocket", -1), "firered")
        self.assertEqual(x.page("firered", 1), "rocket")
        for world in x.ORDER:
            self.assertEqual(x.page(x.page(world, 1), -1), world)
        before = self.path.read_bytes()
        with self.assertRaises(x.Refused):
            self.fly("johto", "johto:second-town")
        self.assertEqual(self.path.read_bytes(), before)
        self.fly("johto")
        x.visit(self.save, "johto:second-town")
        self.fly("rocket")
        self.fly("johto", "johto:second-town")
        self.assertEqual(self.fresh()["location"], "johto:second-town")

    def test_crash_before_atomic_publish_preserves_old_save(self):
        before = self.path.read_bytes()
        p = subprocess.run(
            [sys.executable, "-B", "-c",
             "import os,sys,xgba_campaign_save as x; p=sys.argv[1]; "
             "x.transfer(p,x.load(p),'hoenn',x.ARRIVAL['hoenn'],"
             "preflight=lambda *_: True,before_replace=lambda: os._exit(77))",
             str(self.path)], env={**os.environ, "PYTHONPATH": str(TOOLS)})
        self.assertEqual(p.returncode, 77)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.fresh()["active"], "rocket")
        self.fly("hoenn")
        self.assertEqual(self.fresh()["active"], "hoenn")

    def test_destination_preflight_refuses_without_mutating_save(self):
        before = self.path.read_bytes()
        with self.assertRaisesRegex(x.Refused, "unavailable"):
            self.fly("firered", preflight=lambda *_: False)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.save, x.new_save())

    def test_corrupt_checksum_refused(self):
        broken = json.loads(self.path.read_bytes())
        broken["payload"]["player"]["money"] = 9999
        self.path.write_text(json.dumps(broken))
        with self.assertRaisesRegex(x.Refused, "checksum"):
            x.load(self.path)

    def test_no_duplicate_starter_or_duplicate_specimen(self):
        mon = {"id": "a", "species": "species:eevee"}
        x.receive(self.save, mon, starter=True)
        with self.assertRaisesRegex(x.Refused, "starter already"):
            x.receive(self.save, {"id": "b", "species": "species:eevee"}, starter=True)
        self.fly("firered")
        with self.assertRaisesRegex(x.Refused, "specimen already"):
            x.receive(self.save, mon, starter=True)
        self.assertEqual(self.save["campaigns"]["firered"]["flags"], [])


if __name__ == "__main__":
    unittest.main()
