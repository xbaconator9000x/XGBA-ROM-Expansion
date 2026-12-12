"""Validate exact private terrain from the pinned Monomyth and Unbound extractors."""
import hashlib
import json
from pathlib import Path
import struct

from xgba_campaign_landing_preview import preview_pages

MONO_SHA="9001ae5e45e75c48582ed8c041d995e69685233a171abc1f2507715b68cd20ca"
UNBOUND_SHA="7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7"
ROLES=("grid","border","layers","palette","primary","secondary")

def sha(b):return hashlib.sha256(b).hexdigest()

def read_pack(folder,fields,width,height,secondary_layers=False):
    expect=dict(grid=2*width*height,border=8,layers=12288,palette=416,primary=16384,secondary=16384)
    data={}
    for k,n in expect.items():
        b=(folder/f"{k}.bin").read_bytes()
        if len(b)!=n or fields[k]!=dict(size=n,sha256=sha(b)):
            raise ValueError(f"Unverified/invalid runtime room page: {k}")
        data[k]=b
    if secondary_layers:
        b=(folder/"secondary-layers.bin").read_bytes()
        if fields["secondary-layers"]!=dict(size=len(b),sha256=sha(b)) or len(b)%24:
            raise ValueError("Bad secondary metatile definitions")
        ids=sorted({v&1023 for k in ("grid","border") for v, in struct.iter_unpack("<H",data[k])})
        if len(ids)>512 or any(n>=512+len(b)//24 for n in ids):
            raise ValueError("Donor map exceeds compact metatile contract")
        source=data["layers"]+b
        data["layers"]=b"".join(source[n*24:n*24+24] for n in ids).ljust(12288,b"\0")
        lut={old:i for i,old in enumerate(ids)}
        for k in ("grid","border"):
            data[k]=b"".join(struct.pack("<H",(v&0xfc00)|lut[v&1023]) for v, in struct.iter_unpack("<H",data[k]))
    if any((n&1023)>=512 for k in ("grid","border") for n, in struct.iter_unpack("<H",data[k])):
        raise ValueError("Map grid references metatiles beyond the shared guest bank")
    return data

def load(name,root):
    root=Path(root)
    d=json.loads((root/"manifest.json").read_text())
    if name=="monomyth":
        if d.get("sha256")!=MONO_SHA: raise ValueError("Monomyth donor hash mismatch")
        result={}
        for ident,entry,w,h,lid,header in (("01-00","monoroom",10,8,38,"0x8869f74"),
                                          ("01-01","monolower",12,11,39,"0x8869f90"),
                                          ("00-00","monooutside",54,55,34,"0x8869564")):
            m=d["rooms"][ident]
            if (m["width"],m["height"],m["id"],m["header"])!=(w,h,lid,header):
                raise ValueError("Monomyth map identity mismatch")
            result[entry]=(read_pack(root/ident,m["files"],w,h,entry=="monooutside"),w,h)
        return result
    if name=="unbound":
        m=d["shadow_base"]
        if d.get("source_sha256")!=UNBOUND_SHA or (m["group"],m["map"],m["x"],m["y"],m["width"],m["height"])!=(4,10,1,2,33,25):
            raise ValueError("Unbound Shadow Base donor identity mismatch")
        return {"shadowbase":(read_pack(root,d["pages"],33,25),33,25)}
    raise ValueError("Unknown donor family")

def append(name,root,sidecar,layouts,resources):
    for name,(room,w,h) in load(name,root).items():
        pages=room| (preview_pages(room,w,h) if name in ("monooutside","shadowbase") else {})
        with Path(sidecar).open("ab") as stream:
            for key,block in pages.items():
                if stream.tell()&3:
                    stream.write(bytes(4-(stream.tell()&3)))
                offset=stream.tell()
                stream.write(block)
                row=dict(id=f"new.{name}.{key}.00",offset=offset,length=len(block),sha256=sha(block))
                resources.append(row)
                alias=dict(grid="m",primary="p",secondary="s").get(key)
                if alias:
                    resources.append(dict(row,id=f"rhh.{alias}.{layouts[name][0]:04x}.00"))
