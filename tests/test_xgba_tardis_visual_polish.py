"""Dependency-free palette and exact guarded candidate tests."""
import os, struct, unittest
from pathlib import Path
from tools.xgba_tardis_visual_polish import *
class VisualPolish(unittest.TestCase):
    def test_grayscale_spread(self):
        a=contrast(colors(GRAY));v=struct.unpack('<16H',a)
        self.assertEqual(v[0],0)
        self.assertEqual(min(v[1:]),0)
        self.assertEqual(max(v[1:]),0x7fff)
        self.assertTrue(all((x&31)==(x>>5&31)==(x>>10&31) for x in v))
        self.assertEqual(sorted(range(1,16),key=lambda i:GRAY[i]),sorted(range(1,16),key=lambda i:v[i]))
        self.assertEqual(v[10],v[12])
    def test_wrong_inputs(self):
        for fn in (ghost_contrast,hns_shadowless):
            with self.assertRaises(ValueError):fn(bytes(32))
        with self.assertRaises(ValueError):contrast(b'\x1f\x00'*16)
    @unittest.skipUnless(os.getenv('XGBA_R88_HNS'),'No private reviewed H&S candidate')
    def test_only_shadow_flag(self):
        raw=Path(os.environ['XGBA_R88_HNS']).read_bytes();out=hns_shadowless(raw)
        self.assertEqual(raw[:HNS_SHADOW]+raw[HNS_SHADOW+1:],out[:HNS_SHADOW]+out[HNS_SHADOW+1:])
        self.assertEqual(out[HNS_SHADOW],0x72)
    @unittest.skipUnless(os.getenv('XGBA_R88_GG'),'No private reviewed Ghost candidate')
    def test_only_palette(self):
        raw=Path(os.environ['XGBA_R88_GG']).read_bytes();out=ghost_contrast(raw)
        self.assertEqual(raw[:GG_PALETTE]+raw[GG_PALETTE+32:],out[:GG_PALETTE]+out[GG_PALETTE+32:])
        self.assertEqual(out[GG_PALETTE:GG_PALETTE+32],contrast(colors(GRAY)))
