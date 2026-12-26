#!/usr/bin/env python3
"""Local acceptance replay; fixtures are supplied by path, never generated or bundled."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(condition, what):
    if not condition:
        raise RuntimeError(what)


def row(name, rom, save):
    fields = [name, str(rom.resolve()), str(save.resolve())]
    check(not any(set(x) & set("\t\r\n\0") for x in fields), "invalid local input path")
    return "\t".join(fields)+"\n"


class Driver:
    def __init__(self, process, output):
        self.process = process
        self.output = output

    def cmd(self, command):
        stdin, stdout = self.process.stdin, self.process.stdout
        stdin.write(command+"\n"+("" if command=="status" else "status\n"))
        stdin.flush()
        lines = []
        for line in stdout:
            if line.startswith("STATUS "):
                tail = line.split()
                readiness = [stdout.readline().strip() for _ in range(7)]
                return tail[1], int(tail[2].split("=")[1]), lines, readiness
            lines.append(line.rstrip())
        raise RuntimeError("Coordinator closed unexpectedly: "+str(lines[-10:]))

    def step(self, key, frames):
        return self.cmd(f"step {key} {frames}")

    def hold(self, key, frames, idle):
        self.step(key, frames)
        return self.step("-", idle)

    def cold(self, unbound=False):
        self.step("-", 1000)
        if unbound:
            self.hold("Start", 1, 90)
            self.hold("A", 1, 180)
            self.hold("A", 1, 180)
            self.step("-", 180)
        else:
            for key, idle in (("Start",90),("A",180),("A",120),("A",160),("A",210)):
                self.hold(key, 8, idle)

    def shot(self, name):
        path = self.output/(name+".ppm")
        attempt = 1
        while path.exists():
            attempt += 1
            path = self.output/(f"{name}-attempt{attempt}.ppm")
        _, _, lines, _ = self.cmd("shot "+str(path))
        check("CAPTURED" in lines and path.read_bytes().startswith(b"P6\n240 160\n255\n"), "native LCD not captured")
        return path

    def digest(self, name):
        _, _, lines, _ = self.cmd("digest "+name)
        records = [x for x in lines if x.startswith("DIGEST ")]
        check(len(records)==1 and re.fullmatch(r"DIGEST [\w-]+ native=[0-9a-f]{64} lcd=[0-9a-f]{64} flash=[0-9a-f]{64}",records[0]), "missing native snapshot")
        return records[0]

    def choose(self, advances, row_number, label, expected, previous_generation, accepted):
        self.hold("Up", 8, 40)
        self.hold("A", 8, 120)
        for _ in range(advances):
            self.hold("A", 1, 24)
        for _ in range(row_number):
            self.hold("Down", 1, 24)
        self.shot(label)
        self.hold("A", 8, 120)  # opens native Yes/No
        transfers = []
        # Poll after the key and before idling, so no frames advance a resumed
        # source ahead of its equality check.
        active, generation, lines, _ = self.step("A", 8)
        transfers += [x for x in lines if x.startswith("TRANSFER ")]
        if generation == previous_generation:
            active, generation, lines, _ = self.step("-", 160)
            transfers += [x for x in lines if x.startswith("TRANSFER ")]
        check(active==expected and generation==previous_generation+int(accepted), label+" active route")
        check(len(transfers)==int(accepted), label+" route consumption")
        if accepted:
            check("released_input=1" in transfers[0], label+" input release")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ("binary","gg_rom","gg_flash","rr_rom","rr_flash","ub_rom","ub_flash","output"):
        parser.add_argument(field,type=Path)
    a=parser.parse_args()
    a.output.mkdir()
    cfg=[("ghost-grey",a.gg_rom,a.gg_flash),("radical-red",a.rr_rom,a.rr_flash),("unbound",a.ub_rom,a.ub_flash)]
    before={f:sha(f) for _,r,s in cfg for f in (r,s)}
    with tempfile.TemporaryDirectory() as folder:
        manifest=Path(folder)/"worlds.tsv"
        binary=str(a.binary.resolve())
        argv=[binary,"--local-only",str(manifest),"ghost-grey"]

        def refuse(body, text):
            manifest.write_text(body)
            p=subprocess.run(argv,input="quit\n",text=True,capture_output=True,timeout=30)
            check(p.returncode==2 and text in p.stderr and "ACTIVE " not in p.stdout, "expected preflight refusal: "+text)

        refuse(row("ghost-grey",a.rr_rom,a.gg_flash),"ROM does not match")
        refuse(row("ghost-grey",a.gg_rom,a.rr_flash),"Flash does not match")
        refuse(row("ghost-grey",a.gg_rom,a.gg_flash)*2,"duplicate campaign")
        refuse(row("odyssey",a.gg_rom,a.gg_flash),"no reviewed direct profile")
        manifest.write_text("".join(row(*x) for x in cfg))
        with subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
            try:
                d=Driver(p,a.output)
                active,generation,_,ready=d.cmd("# start")
                check((active,generation)==("ghost-grey",1),"native origin")
                check("emerald not configured" in ready and "radical-red ready" in ready,"native ready mask")
                d.cold()
                d.choose(3,1,"gg-hoenn-selected","ghost-grey",1,False)
                d.shot("gg-hoenn-refused")
                for _ in range(2): d.hold("B",1,100)
                d.choose(3,4,"gg-radical-selected","radical-red",1,True)
                g0=d.digest("ghost-grey")
                d.cold()
                d.shot("rr-native-pallet")
                d.choose(2,3,"rr-borrius-selected","unbound",2,True)
                r0=d.digest("radical-red")
                check(d.digest("ghost-grey")==g0,"suspended Ghost Grey changed in RR")
                d.cold(unbound=True)
                d.shot("ub-native-shadow")
                d.choose(3,2,"ub-ghost-selected","ghost-grey",3,True)
                check(d.digest("ghost-grey")==g0,"resumed Ghost Grey native state/Flash/LCD changed")
                check(d.digest("radical-red")==r0,"suspended RR changed in Unbound")
                u0=d.digest("unbound")
                for record,(_,_,save) in zip((g0,r0,u0),cfg):
                    check(record.endswith("flash="+before[save]),"native Flash changed during test")
                d.shot("gg-resumed")
                d.hold("A",1,120)
                d.hold("Right",16,60)
                d.shot("gg-native-movement")
                check((a.output/"gg-native-movement.ppm").read_bytes()!=(a.output/"gg-resumed.ppm").read_bytes(),"no visible movement after resume")
                p.stdin.write("quit\n");p.stdin.flush()
                check(p.wait(timeout=10)==0,"coordinator did not close cleanly")
            except BaseException:
                p.kill()
                raise
    check(all(sha(path)==h for path,h in before.items()),"unmodified local source cartridges/Flash")
    print("PASS coordinator native 3-hop, 4 input refusals, no Johto, suspended CPU/PPU/Flash/LCD exact")


if __name__=="__main__":
    main()
