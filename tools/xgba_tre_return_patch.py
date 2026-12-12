"""Private, pinned opt-in patch of the original native TRE Fly callback only."""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile
from xgba_whole_rocket_transfer import TRE_SHA, digest

HOOK,FOOTER=0x192e74,0x194254
TAIL,MSG=0x1fff100,0x1fff700
ARM=0x58475231
REQUEST=0x58524731
MAIL_OFFSET=0x60fc0

def patch(rom, out, toolchain, *, three=False):
    raw=Path(rom).read_bytes()
    if digest(raw)!=TRE_SHA:
        raise ValueError("Only exact full Rocket Edition English 3.06 supports this opt-in hook")
    if struct.unpack_from("<I",raw,HOOK)[0]!=0x08192e79 or struct.unpack_from("<I",raw,FOOTER)[0]!=0x09ebaf80:
        raise ValueError("Original Fly dispatcher/table mismatch")
    if any(v!=255 for v in raw[TAIL:MSG+32]):raise ValueError("Reserved private patch padding is not empty")
    def binary(name): return str(Path(toolchain)/("arm-none-eabi-"+name))
    with tempfile.TemporaryDirectory(prefix="xgba-return-") as tmp:
        d=Path(tmp)
        (d/"return.ld").write_text("ENTRY(xgba_rocket_return) SECTIONS { . = 0x09fff100; .text : { *(.text.entry) *(.text*) *(.rodata*) } /DISCARD/ : { *(.ARM.exidx*) *(.comment) } }")
        subprocess.run([binary("gcc"),"-mcpu=arm7tdmi","-mthumb","-Os","-ffreestanding","-fno-builtin",
                        "-fno-unwind-tables","-fno-asynchronous-unwind-tables","-nostdlib",
                        "-Wl,-T,"+str(d/"return.ld"),"-o",str(d/"return.elf"),
                        str(Path(__file__).with_name("xgba_tre_three_hook.c" if three else "xgba_tre_return_hook.c"))],check=True)
        subprocess.run([binary("objcopy"),"-O","binary",d/"return.elf",d/"return.bin"],check=True)
        code=(d/"return.bin").read_bytes()
    if not code or TAIL+len(code)>MSG:raise ValueError("Fly hook exceeds reserved donor padding")
    out_data=bytearray(raw)
    out_data[TAIL:TAIL+len(code)]=code
    # Left native footer hint; existing city confirmation/input remains original.
    label=bytes([0xc6,0xf0,0xcc,0x00,0xbf,0xe1,0xd9,0xe6,0xd5,0xe0,0xd8,0xff])
    if three:
        label=bytes([0xc6,0xba,0xcc,0x00,0xbd,0xd5,0xe1,0xe4,0xd5,0xdd,0xdb,0xe2,0xff])
    out_data[MSG:MSG+len(label)]=label
    struct.pack_into("<I",out_data,HOOK,0x08000001+TAIL)
    struct.pack_into("<I",out_data,FOOTER,0x08000000+MSG)
    with Path(out).open("xb") as f:f.write(out_data)
    return digest(out_data)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom",type=Path);p.add_argument("output",type=Path);p.add_argument("toolchain",type=Path);p.add_argument("--three",action="store_true")
    a=p.parse_args()
    print(patch(a.rom,a.output,a.toolchain,three=a.three))
