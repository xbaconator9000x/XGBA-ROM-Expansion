"""Kill the genuine two-cartridge Fly coordinator at its real atomic switch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import select
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def child(edge, argv):
    # No fake transfer, save, exception or rollback. Stop exactly at the real
    # final rename so the parent can terminate this independent OS process.
    import xgba_whole_rocket_roundtrip as replay
    actual=os.replace
    def boundary(src,dst):
        if Path(src).name!=".CURRENT-return" or Path(dst).name!="CURRENT":
            return actual(src,dst)
        if edge=="after":
            actual(src,dst)
        os.write(1,b"XGBA_RETURN_POINTER_EDGE\n")
        while True:
            select.select([],[],[],3600)
    os.replace=boundary
    sys.argv=[replay.__file__,*argv]
    replay.main()
    raise RuntimeError("Expected the real commit boundary")


def main():
    if len(sys.argv)>3 and sys.argv[1]=="--child":
        return child(sys.argv[2],sys.argv[3:])
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","source-rom","scratch-source-save","rocket-rom","rocket-save","libretro","toolchain"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("source_command",nargs=argparse.REMAINDER)
    a=p.parse_args()
    native=a.source_command[1:] if a.source_command[:1]==["--"] else a.source_command
    if not native: p.error("supply the real native Emerald Fly runner")
    assert a.scratch_source_save.resolve()!=a.rocket_save.resolve()
    original=[a.source_rom,a.rocket_rom,a.rocket_save]
    def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
    initial={path:digest(path) for path in original}
    a.root.mkdir(exist_ok=False,parents=True)
    for edge,wanted in (("before",[0,1]),("after",[1,0])):
        profile=a.root/edge
        profile.mkdir()
        data=profile/"transaction"
        argv=[sys.executable,__file__,"--child",edge,"--root",str(data),
              "--source-rom",str(a.source_rom),"--source-save",str(a.scratch_source_save),
              "--rocket-rom",str(a.rocket_rom),"--rocket-save",str(a.rocket_save),
              "--libretro",str(a.libretro),"--toolchain",str(a.toolchain),"--",*native]
        with (profile/"coordinator-stderr.log").open("w") as err:
            proc=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=err)
            try:
                # Poll raw bytes, not a buffered readline after select.
                pending=b""
                while b"XGBA_RETURN_POINTER_EDGE\n" not in pending:
                    if not select.select([proc.stdout],[],[],300)[0]:
                        raise TimeoutError("Native Fly coordinator did not reach commit boundary")
                    chunk=os.read(proc.stdout.fileno(),65536)
                    if not chunk: raise RuntimeError(f"Coordinator exited before commit; see {err.name}")
                    pending+=chunk
                proc.kill()  # SIGKILL, no transaction cleanup/exception handler.
                if proc.wait(timeout=10)!=-9:
                    raise RuntimeError("Coordinator did not terminate via SIGKILL")
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=10)
        (profile/"coordinator-stdout.log").write_bytes(pending)
        # A genuinely independent resumed host opens only the CURRENT receipt.
        result=subprocess.check_output([sys.executable,str(HERE/"xgba_whole_rocket_recovery.py"),
                                        str(data)],text=True,timeout=30)
        record=json.loads(result)
        if record["quantities"]!=wanted:
            raise ValueError(f"Mixed or wrong pair after {edge} SIGKILL: {result}")
        for game,rom,mode in (("source",a.source_rom,"emerald-cold"),("rocket",a.rocket_rom,"cold")):
            proof=profile/(game+"-cold")
            proof.mkdir()
            command=[sys.executable,str(HERE/"xgba_whole_rocket_native_worker.py"),
                     str(a.libretro),str(rom),record[game],str(proof),mode]
            if game=="source": command+=[initial[a.source_rom]]
            trial=subprocess.run(command,text=True,capture_output=True,check=True,timeout=180)
            (proof/"run.log").write_text(trial.stdout)
        (profile/"recovered.json").write_text(result)
        if {path:digest(path) for path in original}!=initial:
            raise ValueError("Private original ROM/checkpoint bytes were changed")
        print(f"PASS_XGBA_NATIVE_RETURN_SIGKILL edge={edge} owners={wanted} "
              "coherent_pair=1 cold_cores=2 originals_unchanged=1",flush=True)


if __name__=="__main__":
    main()
