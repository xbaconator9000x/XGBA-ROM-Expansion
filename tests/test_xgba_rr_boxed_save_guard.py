import pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import xgba_rr_boxed_save_guard as guard

class BoxedSaveGuard(unittest.TestCase):
    def test_partial_native_sector_refused_even_with_valid_core(self):
        flash=bytearray(32*4096)
        flash[30*4096+474:31*4096]=b'\xff'*(4096-474)
        live=bytes(0x40000)
        cold=bytearray(live)
        cold[0x3c038+474:0x3d028]=b'\xff'*(4080-474)
        baseline=bytes(flash)
        with patch.object(guard,'validate_rom'),patch.object(guard,'checked_sections',return_value=(7,{})),patch.object(guard,'slots',side_effect=ValueError('invalid footer')):
            result=guard.audit(b'',flash,live,cold)
            self.assertFalse(result['safe'])
            self.assertEqual(result['sectors'][30]['live_mismatch_count'],3606)
            self.assertEqual(result['sectors'][30]['first_live_mismatch'],474)
            self.assertTrue(result['sectors'][30]['cold_matches_flash'])
            self.assertFalse(result['sectors'][30]['footer_zero'])
            with self.assertRaisesRegex(ValueError,'departure refused'):guard.require_boxed_departure(b'',flash,live,cold)
        self.assertEqual(flash,baseline)
    def test_valid_core_and_extension_pass(self):
        with patch.object(guard,'validate_rom'),patch.object(guard,'checked_sections',return_value=(5,{})),patch.object(guard,'slots'):
            self.assertTrue(guard.require_boxed_departure(b'',bytes(32*4096),bytes(0x40000),bytes(0x40000))['safe'])

if __name__=='__main__':unittest.main()
