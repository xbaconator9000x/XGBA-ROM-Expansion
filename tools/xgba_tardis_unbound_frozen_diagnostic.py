"""Disposable cold Continue warp for the Frozen Heights site only.

Does not represent story progress. Never use on the player's canonical Flash.
"""
import argparse,struct,hashlib
from pathlib import Path
PIN="45adf5519135e889d9f5ca2b384714afbd6127a9ded033e23cb8cb2f1a244b01"
def checksum(raw):
    a=sum(x for x, in struct.iter_unpack("<I",raw))&0xffffffff
    return ((a>>16)+(a&0xffff))&0xffff
def warp(raw):
    if len(raw)!=131072 or hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError("Wrong exact native first-arrival Flash")
    out=bytearray(raw)
    # Review native CFRU sections and their recorded generation/checksum.
    for sector,sid,n in ((15,0,3876),(16,1,4084)):
        p=sector*4096
        actual,cs,sig,gen=struct.unpack_from("<HHII",raw,p+0xff4)
        if (actual,sig,gen)!=(sid,0x01121999,1) or checksum(raw[p:p+n])!=cs:raise ValueError("Unreviewed native Flash geometry")
    # Standard Continue warp: group3,map66, no warp event, x24,y12.
    out[15*4096+9]|=1
    struct.pack_into("<bbbBhh",out,16*4096+0xc,3,66,-1,0,24,12)
    for sector,n in ((15,3876),(16,4084)):
        p=sector*4096;struct.pack_into("<H",out,p+0xff6,checksum(out[p:p+n]))
    return bytes(out)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);p.add_argument("output",type=Path);a=p.parse_args();data=warp(a.input.read_bytes())
    with a.output.open("xb") as f:f.write(data)
    print(hashlib.sha256(data).hexdigest())
