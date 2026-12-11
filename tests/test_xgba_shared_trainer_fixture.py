from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_tre_sajadi_fixture import BRYAN, KIM, TRAINERS, MIXED_KIM_ENTRY, runtime_rows, SCRIPTS
from xgba_three_world_route35 import CROSSINGS, DESTINATIONS, coordinate_events


class SharedTrainerFixtureTest(unittest.TestCase):
    def test_independent_native_keys_via_one_dispatcher(self):
        rows=runtime_rows(TRAINERS+(BRYAN,))
        for original in ("tre.burned.sajadi","hns.route35.bryan"):
            for kind in ("field","text","portrait"):
                self.assertIn(f'"{original}.{kind}.00"',rows)
        self.assertIn("TRAINER_XGBA_SAJADI",rows)
        self.assertIn("TRAINER_XGBA_BRYAN",rows)
        self.assertEqual(SCRIPTS.count("callnative XgbaImportedTrainerStart"),1)
        self.assertNotIn("BRYAN",SCRIPTS)
        self.assertNotIn("SAJADI",SCRIPTS)

    def test_same_room_requires_distinct_objects_and_slots(self):
        kim = dict(BRYAN, local=2, engine="TRAINER_XGBA_KIM", prefix="hns.route35.kim",
                   source=321, slot=1)
        self.assertIn("TRAINER_XGBA_KIM", runtime_rows(TRAINERS+(BRYAN,kim), field_slots=2))
        for row in (dict(kim,local=1),dict(kim,slot=0),dict(kim,slot=2)):
            with self.assertRaises(ValueError):
                runtime_rows(TRAINERS+(BRYAN,row), field_slots=2)
        with self.assertRaises(ValueError):
            runtime_rows(TRAINERS+(BRYAN,kim))

    def test_stock_field_art_requires_no_external_field_slot(self):
        rows = runtime_rows(TRAINERS+(BRYAN,dict(KIM,stock_field=True)))
        self.assertIn('321, NULL, "hns.route35.kim.text.00"', rows)
        self.assertNotIn('"hns.route35.kim.field.00"', rows)
        self.assertIn('"hns.route35.bryan.field.00"', rows)
        self.assertIn(".party = &gXgbaMixedKimParty", MIXED_KIM_ENTRY)
        self.assertNotIn("SPECIES_TENTACRUEL", MIXED_KIM_ENTRY)

    def test_duplicate_slot_or_native_flag_refused(self):
        with self.assertRaises(ValueError):
            runtime_rows(TRAINERS+(dict(BRYAN,world=1),))
        with self.assertRaises(ValueError):
            runtime_rows(TRAINERS+(dict(BRYAN,engine=TRAINERS[0]["engine"]),))

    def test_original_trigger_coordinates_do_not_ping_pong(self):
        self.assertEqual({(r["x"],r["y"]) for r in coordinate_events("gold")},{(33,7),(34,7)})
        self.assertEqual({(r["x"],r["y"]) for r in coordinate_events("gate")},{(7,9),(7,1)})
        self.assertEqual({(r["x"],r["y"]) for r in coordinate_events("route")},{(13,48),(14,48)})
        for area, _, x, y in DESTINATIONS.values():
            room={2:"gold",3:"gate",4:"route"}[area]
            self.assertNotIn((x,y),[(x,y) for x,y,_ in CROSSINGS[room]])
