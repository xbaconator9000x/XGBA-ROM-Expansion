from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_hns_goldenrod_preflight import remap_layers, widen_layers


class GoldenrodPortTests(unittest.TestCase):
    def test_normal_covered_and_split_follow_real_priority_order(self):
        tiles = tuple(range(1,9))
        self.assertEqual(widen_layers(tiles,0x010), (0x3014,)*4 + tiles)
        self.assertEqual(widen_layers(tiles,0x1000), tiles+(0,)*4)
        self.assertEqual(widen_layers(tiles,0x2000),tiles[:4]+(0,)*4+tiles[4:])
        for bad in [0x3000,0xf000]:
            with self.assertRaisesRegex(ValueError,"priority mode"):
                widen_layers(tiles,bad)
        with self.assertRaisesRegex(ValueError,"palette"):
            widen_layers((0xd001,)*8,0)

    def test_used_metatile_ids_are_mapped_without_affecting_movement(self):
        a,b=0x3000,0x3400|640
        src=struct.pack("<2668H",*((a,b)*1334))
        border=struct.pack("<4H",a,b,a,b)
        primary=tuple(range(1,9))
        secondary=tuple(range(641,649))
        g,e,l,keys=remap_layers(src,border,(primary,secondary),((0,),(0x1000,)))
        self.assertEqual(keys,[0,640])
        self.assertEqual(e,struct.pack("<4H",0x3000,0x3401,0x3000,0x3401))
        self.assertEqual(g[:4],e[:4])
        self.assertEqual(l[:48],struct.pack("<24H",*(widen_layers(primary,0)+widen_layers(secondary,0x1000))))
        self.assertEqual(len(l),12288)

    def test_only_pinned_single_trainer_encoding_is_accepted(self):
        from xgba_hns_trainer_gate import single_trainer_head
        b=b"\x5c\x04\x00"+struct.pack("<HII",17,0x08000010,0x08000018)
        self.assertEqual(single_trainer_head(b,lambda a:a>=0x08000000,lambda a:b"X\xff"),17)
        self.assertIsNone(single_trainer_head(b[:1]+b"\x24"+b[2:],lambda a:True,lambda a:b"X\xff"))
        with self.assertRaises(ValueError):
            single_trainer_head(b,lambda a:False,lambda a:b"X\xff")
        with self.assertRaises(ValueError):
            single_trainer_head(b,lambda a:True,lambda a:b"X")
