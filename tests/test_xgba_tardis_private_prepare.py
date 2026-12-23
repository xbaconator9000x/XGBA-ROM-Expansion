import unittest,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import xgba_tardis_private_prepare as p

class PrepTests(unittest.TestCase):
    def test_bad_size(self):
        with self.assertRaisesRegex(ValueError,"expected"):
            p.prepare(b"x","hns")
    def test_pinned_copy(self):
        with patch.dict(p.SIZE,{"hns":1}),patch.object(p,"digest",return_value=p.HNS_SELECTED):
            self.assertEqual(p.prepare(b"x","hns"),b"x")
    def test_raw_refused(self):
        with patch.dict(p.SIZE,{"hns":1}),patch.object(p,"digest",return_value=p.RAW_ROM["hns"]):
            with self.assertRaisesRegex(ValueError,"ORIGINAL ROM"):p.prepare(b"x","hns")
    def test_migration_required(self):
        with patch.dict(p.SIZE,{"fr":1}),patch.object(p,"digest",side_effect=[p.PINS["fr"],p.FR_SELECTED]),patch.object(p,"move",return_value=b"y") as move:
            self.assertEqual(p.prepare(b"x","fr"),b"y");move.assert_called_once_with(b"x","fr")
    def test_migration_wrong_output(self):
        with patch.dict(p.SIZE,{"fr":1}),patch.object(p,"digest",side_effect=[p.PINS["fr"],"wrong"]),patch.object(p,"move",return_value=b"y"):
            with self.assertRaisesRegex(ValueError,"output SHA mismatch"):p.prepare(b"x","fr")
    def test_unknown_refused(self):
        with patch.dict(p.SIZE,{"fr":1}),patch.object(p,"digest",return_value="unknown"):
            with self.assertRaisesRegex(ValueError,"unreviewed"):p.prepare(b"x","fr")

if __name__=="__main__":unittest.main()
