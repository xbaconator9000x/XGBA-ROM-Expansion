"""Generate two authored diagnostic cartridges and pinned identity header."""
import argparse,hashlib,importlib.util,struct,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def build(out,compiler):
    # Standard GBA boot header assembly already used by the original XGBA probe.
    src=ROOT/"android/xgba-tester/probe/build_probe.py"
    spec=importlib.util.spec_from_file_location("original_probe_header",src)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assets=out/"assets";assets.mkdir(parents=True,exist_ok=True)
    header=out/"generated";header.mkdir(parents=True,exist_ok=True)
    hashes=[]
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for route,name in ((2,"a"),(7,"b")):
            elf=d/f"{name}.elf";raw=d/f"{name}.bin";target=assets/f"route-{name}.gba"
            subprocess.run([str(compiler/"arm-none-eabi-gcc"),"-mcpu=arm7tdmi","-marm","-Os","-ffreestanding","-fno-builtin","-nostdlib","-nodefaultlibs","-ffunction-sections","-fdata-sections",f"-DROUTE={route}",f"-Wl,-T,{HERE/'rom.ld'}","-Wl,-e,_start","-Wl,--gc-sections","-Wl,--build-id=none","-o",str(elf),str(HERE/"route_guest.c"),"-lgcc"],check=True)
            subprocess.run([str(compiler/"arm-none-eabi-objcopy"),"-O","binary",str(elf),str(raw)],check=True)
            module.make_rom(raw,target);data=bytearray(target.read_bytes())
            data[0xa0:0xac]=b"XGBA ROUTE A" if name=="a" else b"XGBA ROUTE B"
            data[0xac:0xb0]=b"XGTA" if name=="a" else b"XGTB"
            data[0xbd]=(-sum(data[0xa0:0xbd])-0x19)&255
            target.write_bytes(data);hashes.append(hashlib.sha256(data).digest())
    content="#ifndef TARDIS_PROBE_IDENTITIES_H\n#define TARDIS_PROBE_IDENTITIES_H\n#include <stdint.h>\n"
    for name,h in zip(("A","B"),hashes):content+=f"static const uint8_t TARDIS_HASH_{name}[32]="+ "{"+",".join(str(v) for v in h)+"};\n"
    content+="#endif\n"
    (header/"tardis_probe_identities.h").write_text(content)
    print("PASS_AUTHORED_ROUTE_ASSETS",*(h.hex() for h in hashes))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);p.add_argument("--compiler",type=Path,default=Path("/usr/bin"));a=p.parse_args();build(a.out,a.compiler)
