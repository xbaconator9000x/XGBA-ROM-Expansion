"""Small single-host controller for the opt-in whole Rocket cartridge handoff."""
from hashlib import sha256
from pathlib import Path
import argparse
import fcntl
import json
import os
import re
import struct
import subprocess
import sys

TRE_SHA="5a02069e9e1166290eb84ea98835158c54a91987ff81d26c210832b238a077ca"
SIGNATURE=0x08012025
ITEM=28
SOURCE_ITEM_SLOT=0x560
TARGET_ITEM_SLOT=0x4c0
SAFFRON_ITEM_SLOT=0x4cc
WAREHOUSE=b"\x22\x3a"
SAFFRON=b"\x01\x0a"


def digest(data): return sha256(data).hexdigest()


def flash_bytes(path):
    raw=Path(path).read_bytes()
    if len(raw) not in (0x20000,0x20010):
        raise ValueError("Native save does not hold exactly 128 KiB Flash")
    return raw[:0x20000]


def checksum(data):
    total=sum(v for v, in struct.iter_unpack("<I",data))&0xffffffff
    return (total+(total>>16))&0xffff


def section(raw, target):
    rows=[]
    sectors=28 if target else 14
    extent=0xff4 if target else 0xf80
    for bank in ((0,) if target else (0,0xe000)):
        rec={}
        for at in range(bank,bank+sectors*0x1000,0x1000):
            sid, crc, sig, counter=struct.unpack_from("<HHII",raw,at+0xff4)
            if sig!=SIGNATURE or sid>=sectors or sid in rec:
                break
            rec[sid]=(at,crc,counter)
        if len(rec)==sectors and len({v[2] for v in rec.values()})==1:
            at,crc,num=rec[1]
            if checksum(raw[at:at+extent])==crc:
                rows.append((num,rec[0][0],at))
    if not rows or (len(rows)>1 and rows[0][0]==rows[1][0]):
        raise ValueError("No unique validated native Flash generation")
    _,base0,base=max(rows)
    qtykey=struct.unpack_from("<H",raw,base0+(0x44 if target else 0xac))[0]
    i,n=struct.unpack_from("<HH",raw,base+item_slot(raw,base,target))
    qty=n^qtykey
    if (i,qty) not in ((0,0),(ITEM,1)):
        raise ValueError("Unexpected first native bag slot")
    return base,extent,qtykey,qty


def item_slot(raw, base, target):
    if not target:
        return SOURCE_ITEM_SLOT
    return SAFFRON_ITEM_SLOT if raw[base+4:base+6]==SAFFRON else TARGET_ITEM_SLOT


def preflight_target(rom, path, checkpoint=WAREHOUSE):
    if not rom.is_file() or digest(rom.read_bytes())!=TRE_SHA:
        raise ValueError("Unpinned full Rocket ROM")
    raw=flash_bytes(path)
    base,_,_,qty=section(raw,True)
    if raw[base+4:base+6]!=checkpoint or qty:
        raise ValueError("Target needs an empty Potion slot at its selected native checkpoint")
    return raw


def edit(raw, target, change):
    base,extent,key,qty=section(raw,target)
    expected=qty+change
    if expected not in (0,1):
        raise ValueError("Would duplicate or lose the one supported Potion")
    out=bytearray(raw)
    slot=item_slot(raw,base,target)
    struct.pack_into("<HH",out,base+slot,ITEM if expected else 0,expected^key)
    struct.pack_into("<H",out,base+0xff6,checksum(out[base:base+extent]))
    assert section(out,target)[3]==expected
    assert all(x==y or i in {base+0xff6,base+0xff7,*range(base+slot,base+slot+4)}
               for i,(x,y) in enumerate(zip(raw,out)))
    return bytes(out)


def stage(root, source_rom, source_sha, source_save, rocket_rom, rocket_save, request, checkpoint=WAREHOUSE):
    if not re.fullmatch(r"[0-9a-f]{64}",source_sha) or digest(source_rom.read_bytes())!=source_sha:
        raise ValueError("Source guest must match its exact accepted build hash")
    if "target_ready=1 request=1 item=28 no_local_warp=1" not in request:
        raise ValueError("No acknowledged physical native Fly input request")
    src=flash_bytes(source_save)
    dst=preflight_target(rocket_rom,rocket_save,checkpoint)
    base,_,_,qty=section(src,False)
    if qty!=1 or struct.unpack_from("<H",src,base+0x32)[0]!=10:
        raise ValueError("Source has no actual Potion or is not in native Littleroot")
    root.mkdir(parents=True,exist_ok=True)
    with (root/"LOCK").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if (root/"CURRENT").exists():raise ValueError("Refusing to overwrite a committed handoff")
        # Preserve both exact original inputs and stage both post-transaction
        # banks. The public generation pointer is only advanced after native proof.
        tag=digest(src+dst+bytes.fromhex(source_sha)+b"pot-transfer-v2")[:32]
        pending=root/tag
        pending.mkdir(exist_ok=False)
        images={"source.before":src,"rocket.before":dst,
                "source.after":edit(src,False,-1),"rocket.after":edit(dst,True,+1)}
        for name,data in images.items():
            durable_write(pending/(name+".private.sav"),data)
        note={"tag":tag,"item":"Potion","source_sha256":source_sha,"rocket_sha256":TRE_SHA,
              "checkpoint":checkpoint.hex(),"images":{n:digest(v) for n,v in images.items()}}
        durable_write(pending/"manifest.json",json.dumps(note,sort_keys=True).encode()+b"\n")
        flush_directory(pending)
        flush_directory(root)
    return pending


def durable_write(path,body):
    with path.open("xb") as out:
        out.write(body);out.flush();os.fsync(out.fileno())


def flush_directory(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def generation(raw, target):
    base=section(raw,target)[0]
    return struct.unpack_from("<I",raw,base+0xffc)[0]


def commit(pending, resaved):
    root=pending.parent
    with (root/"LOCK").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if (root/"CURRENT").exists():raise ValueError("Refusing to overwrite an existing transaction")
        manifest=json.loads((pending/"manifest.json").read_text())
        for n,expected in manifest["images"].items():
            if digest(flash_bytes(pending/(n+".private.sav")))!=expected:
                raise ValueError("Staged generation changed before commit")
        s0=flash_bytes(pending/"source.after.private.sav")
        t0=flash_bytes(pending/"rocket.after.private.sav")
        t1=flash_bytes(resaved)
        base,_,_,qty=section(t1,True)
        if section(s0,False)[3]!=0 or qty!=1 or generation(t1,True)!=generation(t0,True)+1:
            raise ValueError("No verified native Rocket resave with sole Potion")
        if t1[base+4:base+6]!=bytes.fromhex(manifest.get("checkpoint",WAREHOUSE.hex())):
            raise ValueError("Native Rocket save left its exact validated checkpoint")
        durable_write(pending/"rocket.native-resaved.private.sav",t1)
        durable_write(pending/"accepted.json",json.dumps({"source_after":digest(s0),"rocket_after":digest(t1),
                      "target_generation":generation(t1,True),"global_quantity":1}).encode()+b"\n")
        flush_directory(pending)
        pointer=root/".CURRENT-ready"
        durable_write(pointer,(pending.name+"\n").encode())
        os.replace(pointer,root/"CURRENT")
        flush_directory(root)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--source-rom",type=Path,required=True)
    p.add_argument("--source-save",type=Path,required=True)
    p.add_argument("--rocket-rom",type=Path,required=True)
    p.add_argument("--rocket-save",type=Path,required=True)
    p.add_argument("--libretro",type=Path,required=True)
    p.add_argument("source_command",nargs=argparse.REMAINDER)
    a=p.parse_args()
    cmd=a.source_command
    if cmd and cmd[0]=="--":cmd=cmd[1:]
    if not cmd: p.error("provide the actual native source acceptance command after --")
    source_sha=digest(a.source_rom.read_bytes())
    preflight_target(a.rocket_rom,a.rocket_save)
    request=subprocess.run(cmd,check=True,text=True,capture_output=True,timeout=300).stdout
    pending=stage(a.root,a.source_rom,source_sha,a.source_save,a.rocket_rom,a.rocket_save,request)
    worker=Path(__file__).with_name("xgba_whole_rocket_native_worker.py")
    resaved=pending/"uncommitted-native-save.private.sav"
    def play(case,save):
        report=subprocess.run([sys.executable,str(worker),str(a.libretro),str(a.rocket_rom),str(save),
                    str(pending),case],check=True,capture_output=True,text=True,timeout=180)
        print(report.stdout.strip(),flush=True)
    play("save",pending/"rocket.after.private.sav")
    if section(flash_bytes(resaved),True)[3]!=1:
        raise ValueError("Native target save did not keep one Potion")
    # New OS process and fresh core input; no emulator state from the first launch.
    play("cold",resaved)
    commit(pending,resaved)
    print(f"PASS_XGBA_WHOLE_ROCKET_COMMIT flash_generation={generation(flash_bytes(resaved),True)} native_cold_continue=1 source_potion=0 target_potion=1")


if __name__=="__main__":
    main()
