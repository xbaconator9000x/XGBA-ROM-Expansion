#!/usr/bin/env python3
"""Apply a user-supplied UPS to their local base; verify all CRCs, no overwrite."""
import argparse, hashlib, struct, zlib
from pathlib import Path

MAX_ROM=32<<20
MAX_PATCH=64<<20

def decode(base:bytes, patch:bytes):
    if not (0<len(base)<=MAX_ROM and 16<=len(patch)<=MAX_PATCH and patch[:4]==b'UPS1'):
        raise ValueError('Invalid or oversized UPS input')
    source_crc,dest_crc,patch_crc=struct.unpack('<III',patch[-12:])
    if zlib.crc32(base)!=source_crc or zlib.crc32(patch[:-4])!=patch_crc:
        raise ValueError('UPS source or patch CRC mismatch')
    p=4;end=len(patch)-12
    def number():
        nonlocal p
        v=0;s=1
        while p<end:
            c=patch[p];p+=1;v+=(c&127)*s
            if c&128:return v
            s<<=7;v+=s
            if s>1<<35:break
        raise ValueError('Malformed UPS integer')
    if number()!=len(base):raise ValueError('UPS source size mismatch')
    size=number()
    if not len(base)<=size<=MAX_ROM:raise ValueError('Unsupported shrinking or oversized ROM patch')
    out=bytearray(base);out.extend(b'\0'*(size-len(out)));off=0
    while p<end:
        off+=number()
        while True:
            if p>=end:raise ValueError('Truncated UPS operation')
            d=patch[p];p+=1
            if not d:off+=1;break
            if off>=size:raise ValueError('UPS write outside destination')
            out[off]^=d;off+=1
    if zlib.crc32(out)!=dest_crc:raise ValueError('UPS destination CRC mismatch')
    return bytes(out)

def bounded(path,cap):
    if not path.is_file() or path.stat().st_size>cap:raise ValueError('Input missing or oversized')
    return path.read_bytes()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('patch',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    out=decode(bounded(a.base,MAX_ROM),bounded(a.patch,MAX_PATCH))
    with a.output.open('xb') as file:file.write(out)
    print('UPS verified local output',len(out),hashlib.sha256(out).hexdigest())
if __name__=='__main__':main()
