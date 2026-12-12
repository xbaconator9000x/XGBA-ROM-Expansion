"""Check the canonical six-page LCD trace for the old Fly flash and scanline reveal."""
import argparse
from collections import Counter
from pathlib import Path

from PIL import Image


def audit(directory):
    frames = sorted(directory.glob("fly-full-rate-*.png"))
    if [p.stem for p in frames] != [f"fly-full-rate-{i:04d}" for i in range(666)]:
        raise ValueError("Expected complete native LCD trace of five opens and six switches")
    stale_green, scanline_strips, black = [], [], 0
    for i, path in enumerate(frames):
        with Image.open(path) as png:
            if png.size != (240, 160):
                raise ValueError(f"Unexpected LCD size: {path.name}")
            frame = png.convert("RGB")
        # Ignore the border/text. Stock stale overlay leaves a nearly flat sage
        # backdrop with a few old town icons. True Shadow Base contains black
        # negative space, which must not be mistaken for this sage screen.
        content = frame.crop((15, 14, 225, 125))
        (r, g, b), count = Counter(content.getdata()).most_common(1)[0]
        if count * 100 >= content.width * content.height * 94 and g >= 10 and g > r >= b:
            stale_green.append(i)
        rect = frame.getbbox()
        if rect is None:
            black += 1
        elif rect[3] - rect[1] <= 24 and rect[2] - rect[0] >= 120:
            scanline_strips.append(i)
    return stale_green, scanline_strips, black


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--expect-clean", action="store_true")
    opts = parser.parse_args()
    stale, strips, black = audit(opts.directory)
    print(f"Native frames: 666; stale sage: {len(stale)}; partial scanlines: {len(strips)}; blank: {black}")
    if stale or strips:
        print(f"stale indices={stale}; strip indices={strips}")
        if opts.expect_clean:
            raise SystemExit(1)
