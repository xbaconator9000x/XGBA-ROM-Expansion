"""Source-only and optional exact private Ghost Grey candidate proof."""
import sys,unittest,os,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_ghost_grey_direct_mono import build,mono_palette,sha,REQ,request_bytes
class GhostDirectMono(unittest.TestCase):
    def test_same_prior_reviewed_native_request(self):
        self.assertEqual(sha(request_bytes(0x020370b8,0x020370d0,current=3)),REQ)
    def test_mono_palette_has_neutral_channels(self):
        raw=struct.pack('<16H',*[v|(31-v)<<5|v<<10 for v in range(16)])
        for v in struct.unpack('<16H',mono_palette(raw)):
            self.assertEqual(v&31,(v>>5)&31)
            self.assertEqual(v&31,(v>>10)&31)
    def test_bad_donor_rejected_before_art_read(self):
        with self.assertRaisesRegex(ValueError,'Expected exact user supplied'):
            build(bytes(33554432),Path('missing.png'))
    @unittest.skipUnless(os.environ.get('XGBA_GHOST_GREY') and os.environ.get('XGBA_APPROVED_ORANGE'),'Private exact inputs not supplied')
    def test_exact_candidate(self):
        raw=Path(os.environ['XGBA_GHOST_GREY']).read_bytes()
        data=build(raw,Path(os.environ['XGBA_APPROVED_ORANGE']))
        self.assertEqual(sha(data),'9d1fc1b401d60913913daa031a6c05fbcf96067492073d3bd7414a39975f08f2')
        self.assertEqual(len(raw),len(data))
if __name__=='__main__':unittest.main()
