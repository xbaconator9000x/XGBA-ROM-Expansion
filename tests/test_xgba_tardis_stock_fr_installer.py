"""Source-only tests; no private input is required."""
import hashlib
import os
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_stock_fr_installer import build,request_bytes,sha,REQUEST_SHA

class StockFRInstaller(unittest.TestCase):
    def test_request_matches_previous_assemblers_and_stock_pin(self):
        self.assertEqual(sha(request_bytes(0x02021a00,0x02021a18)), 'a31903a5640c690b793fd3eee958c5c953f5eabeb328c83d29825f5397c326ac')
        self.assertEqual(sha(request_bytes(0x02001586,0x0200156e,2)), '8b0914ed692b54f3c79fdd4e6fb4db70d3e0ffedb3601271ac7d0032b120568d')
        self.assertEqual(sha(request_bytes(0x020370b8,0x020370d0)), REQUEST_SHA)
    def test_unrecognized_donor_fails_before_art_read(self):
        with self.assertRaisesRegex(ValueError,'Wrong exact stock'):
            build(bytes(0x1000000),Path('unavailable.png'))
    @unittest.skipUnless(os.environ.get('XGBA_STOCK_FR') and os.environ.get('XGBA_APPROVED_ORANGE'),'Private exact assets not supplied')
    def test_exact_candidate(self):
        raw=Path(os.environ['XGBA_STOCK_FR']).read_bytes()
        out=build(raw,Path(os.environ['XGBA_APPROVED_ORANGE']))
        self.assertEqual(len(out),len(raw))
        self.assertEqual(sha(out),'9c1fb82a8dd6fde8e1dbdd38833d851f43d33cc4332c4d7a5ba7c083cf491ad3')
        self.assertEqual(sum(a!=b for a,b in zip(raw,out)),4167)

if __name__=='__main__':unittest.main()
