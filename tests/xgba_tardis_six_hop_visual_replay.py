"""Opt-in exact native six-hop visual itinerary, one process and silent LCD GIF."""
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
    manifest = a.manifest.resolve()
    inputs=tuple(Path(item) for line in manifest.read_text().splitlines()
                 if line and not line.startswith("#") for item in line.split("\t")[1:])
    before=tuple(sha(x) for x in inputs)
    command=[a.binary.resolve(),"--visual-resident",manifest,"heart-soul"]
    timeline = 0
    saved_durations, saved_hashes = [], []
    pending = None
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as proc, (out/"replay.log").open("x") as log, (out/"Johto-six-hop.gif").open("xb") as gif:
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
            # Actual native menu inputs only. No boot, state load, RAM
            # injection, snapshot substitution or source screen stitching.
            names={1:"firered",2:"emerald",3:"ghost-grey",4:"unbound",
                   5:"odyssey",6:"radical-red",7:"heart-soul"}
            path=(7,1,3,2,4,5,3)
            for generation,(current,target) in enumerate(zip(path,path[1:]),1):
                if current==7:
                    run("Up=1 -=24 A=1 -=120")
                    for press in range(8):
                        run("A=1 -=120")
                else:
                    run("Up=8 -=40 A=8 -=120 A=1 -=120 A=1 -=120")
                rank=tuple(i for i in names if i!=current).index(target)
                for press in range(rank):
                    run("Down=1 -=25")
                mark(f"menu-{generation}.ppm")
                run("A=8 -=120 A=8 -=160 -=618 -=180")
                check(cmd("status")[:2]==(names[target],generation+1),
                      f"native arrival {names[target]} at generation {generation+1}")
                check(transfers[-1]==f"TRANSFER {names[current]} {names[target]} generation={generation} released_input=1",
                      "authenticated direct route")
                check(sum("native walk-out complete" in line for line in events)==generation,
                      "native automatic walk-out")
                mark(f"arrived-{generation}.ppm")
                run("-=100")
                cmd("digest "+names[target])
            check(len(transfers)==6,"six authentic native requests")
            check(tuple(sha(x) for x in inputs) == before, "input ownership")
            flush(pending)
            gif.write(b";")
            proc.stdin.write("quit\n")
            proc.stdin.flush()
            check(proc.wait(timeout=15)==0, "clean coordinator exit")
        except BaseException:
            proc.kill()
            raise
    with Image.open(out/"Johto-six-hop.gif") as result:
        check(result.n_frames==len(saved_hashes), "missing GIF frames")
        for i, (frame, duration) in enumerate(zip(saved_hashes, saved_durations)):
            result.seek(i)
            check(hashlib.sha256(result.convert("RGB").tobytes()).hexdigest()==frame
                  and result.info["duration"]==duration, f"GIF frame {i} differs from native")
    print(f"PASS D intro and six visual resident routes; {len(saved_hashes)} exact silent LCD frames. No shared-party claim.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("binary","manifest","output"):
        parser.add_argument(k,type=Path)
    replay(parser.parse_args())
