import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_tre_sajadi_fixture import ENTRY, SCRIPTS, map_event
from xgba_tre_sajadi_preflight import ROSTER, TRAINER


class BurnedTowerBattleFixtureTest(unittest.TestCase):
    def test_source_encounter_is_not_a_remapped_emerald_trainer(self):
        self.assertEqual(TRAINER,751)
        self.assertEqual(ROSTER,((126,72),(219,73),(110,73),(126,74)))
        for mon,lvl in (('MAGMAR',72),('MAGCARGO',73),('WEEZING',73),('MAGMAR',74)):
            self.assertIn(f'SPECIES_{mon}, .lvl = {lvl}',ENTRY)
        self.assertIn('callnative XgbaImportedTrainerCheck',SCRIPTS)
        self.assertIn('msgbox gXgbaImportedTrainerText',SCRIPTS)

    def test_keeps_exorcist_and_adds_trainer_where_found_in_source(self):
        base={"object_events":[{"x":14,"y":3,"script":"Gift"}]}
        result=json.loads(map_event(json.dumps(base)))
        self.assertEqual(base["object_events"][0],result["object_events"][0])
        self.assertEqual((1,10), tuple(result["object_events"][1][k] for k in ('x','y')))
        self.assertEqual(result["object_events"][1]["graphics_id"],"OBJ_EVENT_GFX_XGBA_SAJADI")
