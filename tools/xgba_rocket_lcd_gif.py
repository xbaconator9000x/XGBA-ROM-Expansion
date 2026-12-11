"""Encode only chronological native LCD samples, once gameplay checks pass."""
from pathlib import Path

from PIL import Image


def encode_rocket_lcd_gif(directory: Path, output: Path) -> None:
    frames = sorted(directory.glob("rocket-record-*.png"))
    if not 4 <= len(frames) <= 720 or any(
            path.name != f"rocket-record-{i:04d}.png" for i, path in enumerate(frames)):
        raise ValueError("Rocket LCD capture sequence missing bounded consecutive frames")
    decoded = []
    for filename in frames:
        with Image.open(filename) as im:
            if im.format != "PNG" or im.size != (240, 160):
                raise ValueError("Rocket frame is not a native GBA LCD PNG")
            decoded.append(im.convert("RGB"))
    # GIF durations are centiseconds. 80+80+90 ms over three samples keeps
    # five GBA frames per sample at approximately 12 fps without resampling.
    durations = [90 if i % 3 == 2 else 80 for i in range(len(frames))]
    temporary = output.with_suffix(".tmp")
    try:
        decoded[0].save(temporary, format="GIF", save_all=True, append_images=decoded[1:],
                        duration=durations, loop=0, optimize=False, disposal=1)
        with Image.open(temporary) as gif:
            if gif.size != (240, 160) or gif.n_frames < 4:
                raise AssertionError("Rocket GIF is not animated native-size footage")
            actual_ms = 0
            for idx in range(gif.n_frames):
                gif.seek(idx)
                actual_ms += gif.info.get("duration", 0)
            if actual_ms != sum(durations):
                raise AssertionError("Rocket GIF playback timing changed")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    for filename in frames:
        filename.unlink()
