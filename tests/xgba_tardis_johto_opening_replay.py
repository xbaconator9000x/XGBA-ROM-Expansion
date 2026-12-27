"""Opt-in native exact H&S D intro / Pallet resident acceptance and silent LCD GIF."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess

from xgba_tardis_coordinator_replay import Driver, check, row, sha

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "tools"))
from xgba_tardis_shared_transition import stage
from xgba_tardis_shared_potion import checked_sections, EXPECTED_TABLE


def replay(a):
    import numpy as np
    from PIL import Image, GifImagePlugin

    out = a.output.resolve()
    out.mkdir()
    inputs = a.hns_rom, a.hns_save, a.fr_rom, a.fr_save
    before = tuple(sha(x) for x in inputs)
    manifest = out/"worlds.tsv"
    manifest.write_text(row("heart-soul", *inputs[:2])+row("firered", *inputs[2:]))
    command = [a.binary.resolve(), "--shared-johto-opening-resident", manifest,
               "heart-soul", ROOT/"tools/xgba_tardis_shared_transition.py"]
    timeline = 0
    saved_durations, saved_hashes = [], []
    pending = None
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as proc, (out/"replay.log").open("x") as log, (out/"D-to-Pallet.gif").open("xb") as gif:
        driver = Driver(proc, out)
        transfers = []
        events = []

        def cmd(c):
            log.write(f"> {c}\n")
            result = driver.cmd(c)
            for line in result[2]:
                check(not line.startswith(("ERROR", "SHARED REFUSED", "RESIDENT REFUSED")), line)
                events.append(line)
                if line.startswith("TRANSFER "):
                    transfers.append(line)
                log.write(line+"\n")
            log.flush()
            return result

        def flush(p):
            if p is None:
                return
            if len(saved_hashes) == 1:
                blocks, _ = GifImagePlugin.getheader(p, info={"loop": 0})
                gif.writelines(blocks)
            gif.writelines(GifImagePlugin.getdata(p, duration=saved_durations[-1],
                                                 disposal=1, include_color_table=True))

        def mark(name):
            path = out/name
            cmd("shot "+str(path))
            return path.read_bytes()[15:]

        def record(n):
            nonlocal timeline, pending
            path = out/"frame.ppm"
            pixels = mark("frame.ppm")
            path.unlink()
            check(len(pixels) == 240*160*3, "bad native LCD")
            # 59.7275 source frames per second, using cumulative GIF 10ms ticks.
            n_ms = (round((timeline+n)*1_000_000/597275)
                    - round(timeline*1_000_000/597275))*10
            timeline += n
            if not n_ms:
                return
            digest = hashlib.sha256(pixels).hexdigest()
            if saved_hashes and digest == saved_hashes[-1]:
                saved_durations[-1] += n_ms
                return
            flush(pending)
            rgb = np.frombuffer(pixels, dtype="u1").reshape(-1,3).astype("u4")
            palette, indices = np.unique(rgb[:,0]<<16 | rgb[:,1]<<8 | rgb[:,2], return_inverse=True)
            check(len(palette)<=256, "native LCD pixel colours exceed GIF format")
            colors = np.stack((palette>>16, (palette>>8)&255, palette&255), axis=-1).astype("u1").flatten().tolist()
            pending = Image.fromarray(indices.astype("u1").reshape(160,240)).convert("P")
            pending.putpalette(colors+[0]*(768-len(colors)))
            saved_hashes.append(digest)
            saved_durations.append(n_ms)

        def run(sequence, capture=True):
            for token in sequence.split():
                key, count = token.split("=")
                n = int(count)
                stride = 8 if capture else n
                for i in range(0,n,stride):
                    frames = min(n-i,stride)
                    cmd(f"step {key} {frames}")
                    if capture:
                        record(frames)

        def flash(name):
            path = out/name
            cmd("flash "+str(path))
            return path.read_bytes()

        try:
            run("-=1500 Start=8 -=90 A=8 -=180 Up=12 -=100", False)
            run("Down=14 -=360")
            mark("d-first.ppm")
            for press in range(49):
                run("A=1 -=180")
            mark("d-finished.ppm")
            run("Start=1 -=120 Down=1 -=20 Down=1 -=20 Down=1 -=20 A=1 -=120 A=1 -=120 A=1 -=240 A=1 -=240")
            source = flash("johto-native.sav")
            generation, slots = checked_sections(source, EXPECTED_TABLE)
            sb = b"".join(source[slots[i]:slots[i]+EXPECTED_TABLE[i][1]] for i in range(1,5))
            pos = struct.unpack_from("<hh", sb, 4)
            intro = struct.unpack_from("<H", sb, 0x1abc+2*0xf7)[0]
            story = struct.unpack_from("<H", sb, 0x1abc+2*0x75)[0]
            check((generation, pos, intro, story, sb[0x238]) == (3,(23,12),1,2,0), "normal New Bark save after D")
            cmd("checkpoint")
            if a.revised:
                run("Up=1 -=24")
            run("A=1 -=120")
            mark("board-first-text.ppm")
            for press in range(8):
                run("A=1 -=120")
            mark("destination-menu.ppm")
            run("A=8 -=120")
            run("A=8 -=840")
            check(cmd("status")[:2] == ("firered",2), "native Pallet arrival")
            check(transfers == ["TRANSFER heart-soul firered generation=1 released_input=1"], "one native transfer")
            check(any("native walk-out complete" in line for line in events), "native auto walk-out")
            check(any("boot/reset/input injection=0" in line for line in events), "no native reboot during handoff")
            mark("pallet-exit.ppm")
            actual = flash("pallet-native.sav")
            expected, ledger = stage(None,"heart-soul","firered",1,source,a.fr_save.read_bytes())
            check(actual == expected, "independently staged native Pallet Flash")
            check(tuple(sha(x) for x in inputs) == before, "input ownership")
            flush(pending)
            gif.write(b";")
            proc.stdin.write("quit\n")
            proc.stdin.flush()
            check(proc.wait(timeout=15)==0, "clean coordinator exit")
        except BaseException:
            proc.kill()
            raise
    with Image.open(out/"D-to-Pallet.gif") as result:
        check(result.n_frames==len(saved_hashes), "missing GIF frames")
        for i, (frame, duration) in enumerate(zip(saved_hashes, saved_durations)):
            result.seek(i)
            check(hashlib.sha256(result.convert("RGB").tobytes()).hexdigest()==frame
                  and result.info["duration"]==duration, f"GIF frame {i} differs from native")
    print(f"PASS D intro, saved state, native walk-in, same-session Pallet walk-out, {len(saved_hashes)} exact silent LCD frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("binary","hns_rom","hns_save","fr_rom","fr_save","output"):
        parser.add_argument(k,type=Path)
    parser.add_argument("--revised",action="store_true",help="face phonebox after revised dialogue")
    replay(parser.parse_args())
