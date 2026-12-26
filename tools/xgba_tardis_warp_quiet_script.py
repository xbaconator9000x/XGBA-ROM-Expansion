"""Exact approved local H&S D and gated Unbound native script fix.
Successful authenticated request immediately releases and ends native script,
rather than leaving a post-request dialogue blocking the suspended map.
Unavailable/error path unchanged; no protected assets included."""
import argparse,hashlib,struct
from pathlib import Path
from xgba_tardis_direct_ee import menu
from xgba_tardis_unbound_direct import request
HNS='b70356d779c12404b18e35e2a8614117094fadcd1dfb3568bda7084fcc8e9d45'
UB='22e917206dd9aeb7761863e07c3942d63ddbe18d34527b60b931edb7da25de42'
UB_BATTLE='b94e03c157ebb1e7848eb60ab04f76bc84c44996d449df4f7a8debcf1e1dea51'
def digest(b):return hashlib.sha256(b).hexdigest()
def build(raw,toolchain):
    pin=digest(raw);out=bytearray(raw)
    if pin in (HNS,'f3d1be20fe968ddcb92e77f2a6946b8d4ec9ec08f1ca82ad1ab28ef7f80afe2f'):
        off=raw.find(bytes.fromhex('0f00d9e9380809040511e93808'),0x38e826,0x38e914);assert off>=0
        out[off:off+5]=bytes.fromhex('0511e93808')
    elif pin in (UB,UB_BATTLE):
        code=request(toolchain);base=0x1ffc000;data,labels=menu(0x08000000+base+len(code),0x08000000+base+1,current=4,static_id=65,labels=True)
        assert raw[base:base+len(code)]==code and raw[base+len(code):base+len(code)+len(data)]==data
        pattern=b'\x0f\x00'+struct.pack('<I',labels['ready'])+b'\x09\x04\x05'+struct.pack('<I',labels['exit'])
        off=raw.find(pattern,base+len(code),base+len(code)+len(data));assert off>=0
        out[off:off+5]=b'\x05'+struct.pack('<I',labels['exit'])
    else:raise ValueError('Wrong exact reviewed warp source cartridge')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('rom',type=Path);p.add_argument('toolchain',type=Path);p.add_argument('output',type=Path);a=p.parse_args();b=build(a.rom.read_bytes(),a.toolchain);a.output.open('xb').write(b);print(digest(b))
