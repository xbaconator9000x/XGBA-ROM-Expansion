import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_hns_shadow import without_automatic_shadow

class ShadowTest(unittest.TestCase):
    def setUp(self):
        self.other='const struct ObjectEventGraphicsInfo gOther = {\n    .shadowSize = SHADOW_SIZE_S, .inanimate = TRUE,\n};\n'
        self.tardis='const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis = {\n    .shadowSize = SHADOW_SIZE_S, .inanimate = TRUE,\n};\n'
    def test_only_tardis_shadow_disabled(self):
        original=self.other+self.tardis+self.other
        expected=self.other+self.tardis.replace('SHADOW_SIZE_S','SHADOW_SIZE_NONE')+self.other
        self.assertEqual(without_automatic_shadow(original),expected)
    def test_missing_duplicate_and_changed_object_rejected(self):
        for bad in [self.other,self.tardis+self.tardis,self.tardis.replace('SHADOW_SIZE_S','SHADOW_SIZE_M')]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                without_automatic_shadow(bad)
