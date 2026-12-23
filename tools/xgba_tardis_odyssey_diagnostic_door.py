"""Local diagnostic ONLY: redirect the three tiles of the opening house exit.
This bypasses story traversal for a bounded native rendering and return test.
Never register this cartridge for normal campaign use.
"""
import argparse, hashlib
from pathlib import Path
BASE='538241efdc1b630252c0ac83c532c10f4bc3375a669c350e0f18fc30145be38f'
OUT='72f2a3b5a3bdfb757c6ba97d5f8f4bea162843979a746fff6e23d0f43cb3b969'

def diagnostic_door(data):
    digest=lambda b:hashlib.sha256(b).hexdigest()
    if digest(data)!=BASE:
        raise ValueError('Expected exact Odyssey return-only fixture')
    out=bytearray(data)
    for offset in (0x71ccd4,0x71ccdc,0x71cce4):
        if data[offset+5:offset+8] != bytes((2,1,3)):
            raise ValueError('Opening house exit differs from reviewed donor')
        out[offset+5:offset+8]=bytes((1,7,3))
    if digest(out)!=OUT:
        raise ValueError('Unexpected diagnostic output')
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('local_return',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    data=diagnostic_door(a.local_return.read_bytes())
    with a.output.open('xb') as f:f.write(data)
