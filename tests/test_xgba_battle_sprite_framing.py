import unittest
from xgba_battle_sprite_framing import *

class TestFraming(unittest.TestCase):
    def test_roundtrip_tiled_indices(self):
        a=[[((x+3*y)%15)+1 for x in range(64)] for y in range(64)]
        self.assertEqual(pixels(tiles_from_pixels(a)),a)

    def test_bidirectional_lossless_baselines(self):
        a=[[0]*64 for _ in range(64)]
        for y in range(16,49):
            for x in range(7,52):
                if (x+y)%3:a[y][x]=((x+y)%15)+1
        raw=tiles_from_pixels(a)
        ghost=translate_bottom(raw,63)
        self.assertEqual(bounds(pixels(ghost)),(7,31,51,63))
        self.assertEqual(translate_bottom(ghost,48),raw)
        self.assertEqual(translate_bottom(ghost,63),ghost)
        self.assertEqual(a[16:49],pixels(ghost)[31:64])

    def test_clip_and_empty_fail_closed(self):
        a=[[0]*64 for _ in range(64)];a[0][0]=1;a[63][63]=2
        with self.assertRaisesRegex(ValueError,'clip'):translate_bottom(tiles_from_pixels(a),48)
        with self.assertRaisesRegex(ValueError,'empty'):translate_bottom(bytes(2048),63)
        with self.assertRaisesRegex(ValueError,'64x64'):translate_bottom(bytes(1024),63)

if __name__=='__main__':unittest.main()
