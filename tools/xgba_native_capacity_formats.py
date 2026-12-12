"""Private native format controls: exact legacy LZ and deliberate padded provider."""
import argparse
from hashlib import sha256
import json,struct,subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("original",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("mode",choices=("legacy","padded"))
    x=p.parse_args();original=x.original;out=x.output
    m=json.loads((original/"capacity-4.private.json").read_text())
    meta=json.loads((original/"identity.json").read_text())
    d=bytearray((original/m["data_file"]).read_bytes())
    rom=bytearray((original/"capacity.private.gba").read_bytes())
    elf=original/"capacity.private.elf"
    page=next(row for row in m["resources"] if row["id"]==f"rhh.s.{meta['first']:04x}.00")
    sz=page["length"]
    if sz!=5088:raise ValueError("Expected exact native Petalburg secondary size")
    at=page["offset"]; pixels=d[at:at+sz]
    if x.mode=="legacy":
        nm=subprocess.check_output(["arm-none-eabi-nm","-g",str(elf)],text=True)
        syms={row.split()[-1]:int(row.split()[0],16) for row in nm.splitlines() if len(row.split())==3}
        pointer=syms["gTileset_Petalburg"]-0x08000000+4
        image=syms["gTilesetTiles_Petalburg"]
        if struct.unpack_from("<I",rom,pointer)!=(image,):
            raise ValueError("Pinned compiled secondary tiles pointer is not known")
        # Genuine supported legacy LZ stream (all literals, intentionally no
        # compressed backrefs) derived solely from the fixture's authored pack.
        legacy=struct.pack("<I",(sz<<8)|0x10)+b"".join(b"\0"+pixels[i:i+8] for i in range(0,sz,8))
        tail=0x1ffe000
        if tail+len(legacy)>len(rom) or any(b not in (0xff,0) for b in rom[tail:tail+len(legacy)]):
            raise ValueError("No safe padding for the private legacy test stream")
        rom[tail:tail+len(legacy)]=legacy
        struct.pack_into("<I",rom,pointer,0x08000000+tail)
        m["source_identity"]["sha256"]=sha256(rom).hexdigest()
    else:
        padded=pixels+bytes(32)
        page.update(offset=len(d),length=len(padded),sha256=sha256(padded).hexdigest())
        d.extend(padded)
    out.mkdir(exist_ok=False,parents=True)
    (out/"capacity.private.gba").write_bytes(rom)
    (out/"capacity.private.elf").symlink_to(elf.resolve())
    (out/"identity.json").write_text(json.dumps(meta)+"\n")
    (out/m["data_file"]).write_bytes(d)
    (out/"capacity-4.private.json").write_text(json.dumps(m)+"\n")
if __name__=="__main__":main()
