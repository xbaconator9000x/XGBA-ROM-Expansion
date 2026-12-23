import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_party_transaction import split_native_save
from xgba_tardis_party_shared_stage import stage_joined
class JoinedParty(unittest.TestCase):
 def test_preserves_rtc_opaque(self):
    flash=bytes([0x5a])*131072;rtc=bytes(range(16))
    self.assertEqual(split_native_save(flash),(flash,b''))
    self.assertEqual(split_native_save(flash+rtc),(flash,rtc))
    self.assertEqual(b''.join(split_native_save(flash+rtc)),flash+rtc)
    for bad in (flash[:-1],flash+rtc[:-1],flash+rtc+b'x'):
        with self.assertRaisesRegex(ValueError,'container length'):split_native_save(bad)
 def test_invalid_fixture_refused_before_rom_open(self):
    with self.assertRaisesRegex(ValueError,'New Bark fixture'):stage_joined(Path('not-local-hns'),Path('not-local-fr'),b'',b'',b'')
if __name__=='__main__':unittest.main()
