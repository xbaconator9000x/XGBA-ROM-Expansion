import struct
import unittest
from xgba_origin_follower_palette import high_contrast_gray

class FollowerPaletteTests(unittest.TestCase):
    def test_high_contrast_preserves_transparency_and_unused_slots(self):
        a=[0x7fff,0x190a,0x3e9a,0x842,0x7fbd,0x5ed6,0x29d7,0x26bf,
           0x1124,0x214e,0x2288,0x5b7,0,0,0,0]
        result=struct.unpack('<16H',high_contrast_gray(struct.pack('<16H',*a)))
        self.assertEqual(result[0],a[0]);self.assertEqual(result[12:],[0,0,0,0] if isinstance(result,list) else (0,0,0,0))
        self.assertTrue(all((v&31)==((v>>5)&31)==((v>>10)&31) for v in result[1:]))
        self.assertEqual(min(v&31 for v in result[1:12]),0)
        self.assertEqual(max(v&31 for v in result[1:12]),31)
        lum=lambda v:3*(v&31)+6*((v>>5)&31)+((v>>10)&31)
        ordered=sorted(range(1,12),key=lambda n:lum(a[n]))
        self.assertEqual(sorted(result[n] for n in ordered),[result[n] for n in ordered])
    def test_invalid_palette_refused(self):
        for raw in (b'',bytes(32),b'\xff'*32):
            with self.assertRaises(ValueError):high_contrast_gray(raw)

if __name__=='__main__':unittest.main()
