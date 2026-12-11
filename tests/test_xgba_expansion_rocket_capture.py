"""Mechanical recorder checks, not gameplay footage or proof."""
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_rocket_lcd_gif import encode_rocket_lcd_gif


class RocketCaptureTests(unittest.TestCase):
    def test_native_lcd_loop_preserves_time_and_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            colors = [(0, 0, 0), (255, 0, 0), (0, 255, 0), (0, 0, 255)]
            for i, color in enumerate(colors):
                Image.new("RGB", (240, 160), color).save(root / f"rocket-record-{i:04d}.png")
            movie = root/"sample.gif"
            encode_rocket_lcd_gif(root, movie)
            with Image.open(movie) as gif:
                self.assertEqual(gif.n_frames, len(colors))
                for i, color in enumerate(colors):
                    gif.seek(i)
                    self.assertEqual(gif.convert("RGB").getpixel((0, 0)), color)
            self.assertEqual(list(root.glob("*.png")), [])

    def test_reject_missing_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in [0, 1, 3, 4]:
                Image.new("RGB", (240, 160)).save(root / f"rocket-record-{i:04d}.png")
            with self.assertRaisesRegex(ValueError, "consecutive frames"):
                encode_rocket_lcd_gif(root, root/"sample.gif")
