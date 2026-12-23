"""Diagnostic ROM only: stage a fictional native Pallet Save using the PC.

Do not use for a travel proof mount or distribute its output. After staging
the native Save, mount the normal phonebox fixture (without this bridge).
"""
import argparse,hashlib,struct
from pathlib import Path
BASE=0x08000000
PIN='95ab34c9c2d2d399dfb7a6ef426154888ee83208778dea3a62e9063bb5e8308f'
FREE=0x1fe0000
def build(rom):
    if hashlib.sha256(rom).hexdigest()!=PIN:raise ValueError('Staging requires the exact phonebox fixture')
    # In the ordinary 4/1 bedroom, the decorative PC is a native background event.
    e=0x3b978c
    p=struct.unpack_from('<I',rom,e+16)[0]-BASE+12
    assert rom[p:p+12]==bytes.fromhex('0100010000000000002a8e08')
    warp=struct.pack('<BBBBHHB',0x39,3,0,0xff,25,14,2)
    assert rom[FREE:FREE+len(warp)]==b'\xff'*len(warp)
    out=bytearray(rom);out[FREE:FREE+len(warp)]=warp
    struct.pack_into('<I',out,p+8,BASE+FREE)
    return bytes(out)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('fixture',type=Path);a.add_argument('output',type=Path);args=a.parse_args()
    data=build(args.fixture.read_bytes())
    with args.output.open('xb') as f:f.write(data)
