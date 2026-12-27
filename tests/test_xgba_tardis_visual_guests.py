import unittest,sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_visual_guests import PINS,relabel,sha
class VisualGuests(unittest.TestCase):
    def test_unknown_rom_refused(self):
        for name in PINS:
            with self.assertRaisesRegex(ValueError,'exact reviewed visual source'):
                relabel(name,bytes(32<<20))
    @unittest.skipUnless(os.environ.get('XGBA_VISUAL_GUEST_RECEIPTS'),'private exact local guest inputs')
    def test_relabel_exact(self):
        p=Path(os.environ['XGBA_VISUAL_GUEST_RECEIPTS'])
        for name in PINS:
            b=(p/(name+'-visual.gba')).read_bytes()
            out=relabel(name,b)
            self.assertEqual(sha(out),PINS[name][2])
            self.assertEqual(out,(p/(name+'-present.gba')).read_bytes())
