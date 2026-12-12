"""Deterministic authored native-map capacity benchmark (private outputs only)."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json, struct, subprocess
from pathlib import Path
from xgba_expansion_source_adapter import patched_source,_one
from xgba_expansion_map_pages import indexed_gba_tiles

PAGE=16384
BOOT=bytes((i*7+47)%256 for i in range(PAGE))
BOOTID="expansion.emerald.bridge"
START=32*1024*1024+8192
WALK_Y=8


def dimensions(i,count):
    if i>=count-4:
        return (32,203)  # (32+15)×(203+14)=10,199 native backup cells.
    return (20,20)


def name(i):return f"XgbaBench{i:03}"
def map_id(i):return f"MAP_XGBA_BENCH_{i:03}"
def layout_id(i):return f"LAYOUT_XGBA_BENCH_{i:03}"
def smap(w,h,i,external):
    data=[0x3001]*(w*h)
    # A deterministic meter/line motif outside the walk lane and an exact
    # per-room map signature that is visibly different from the ROM base.
    for y in range(2,min(8,h)):
        for x in range(2,min(w-2,18)):
            if ((i+1)>>(x%8))&1 and ((y+i)%3):
                data[y*w+x]=0x3002 if external else 0x3000
    for x in range(w):
        data[10*w+x]=0x3001 if (x+i)%2 else (0x3002 if external else 0x3000)
    return struct.pack("<"+"H"*len(data),*data)


def tileset(source,kind):
    path="data/tilesets/"+("primary/general/tiles.png" if kind=="p" else "secondary/petalburg/tiles.png")
    if kind=="s":
        # Exactly the pinned own INCGFX -num_tiles contract, not PNG's padded last tile.
        primary_size=159*32
        original=source/"build/assets/data/tilesets/secondary/petalburg/tiles.png_num_tiles_159__Wnum_tiles.4bpp"
        raw=original.read_bytes()
        if len(raw)!=primary_size:raise ValueError("Pinned secondary declares 159 real tiles")
        return raw
    return indexed_gba_tiles(source,path,512)


def shaped_tiles(raw,i):
    # Native 4bpp nibble patterns are deterministic and differentiated by
    # authenticated content, not a differently named identical filler.
    out=bytearray(raw)
    off=64
    out[off:off+2]=bytes((i&255,(i>>8)&255))
    return bytes(out)


@contextmanager
def shells(src,count,measure_overflow,distinct,seamless):
    groups=src/"data/maps/map_groups.json"; layouts=src/"data/layouts/layouts.json"; events=src/"data/event_scripts.s"
    headers=src/"src/data/tilesets/headers.h"
    g0,l0,e0,head0=(p.read_bytes() for p in (groups,layouts,events,headers))
    g,l=json.loads(g0),json.loads(l0)
    base=len(l["layouts"])+1
    group=g["group_order"][0]
    if len(g[group])+count+measure_overflow>=250:raise ValueError("Native map-number ceiling")
    template=l["layouts"][9]
    field_template=json.loads((src/"data/maps/LittlerootTown/map.json").read_text())
    make=[]; includes=[]; tiles=[]
    try:
        for i in range(count+measure_overflow):
            n=name(i); w,h=(32,204) if i==count else dimensions(i,count)
            data, scripts=src/"data/layouts"/n,src/"data/maps"/n
            for d in (data,scripts):
                d.mkdir();make.append(d)
            row_layout=dict(template,id=layout_id(i),name=n+"_Layout",width=w,height=h,
                            blockdata_filepath=f"data/layouts/{n}/map.bin")
            if distinct:
                symbol=f"gTileset_XgbaBenchPrimary{i:03}"
                row_layout["primary_tileset"]=symbol
                source=head0.decode().split("const struct Tileset gTileset_General =",1)[1].split("};",1)[0]
                tiles.append(f"const struct Tileset {symbol} ={source}}};\n")
            l["layouts"].append(row_layout)
            (data/"map.bin").write_bytes(smap(w,h,i,False))
            con=[]; entries=[]; code=[]
            for step,x,label in ((-1,1,"West"),(1,w-2,"East")):
                nxt=i+step
                if not 0<=nxt<count+measure_overflow:continue
                if seamless:
                    con.append(dict(map=map_id(nxt),offset=0,direction="right" if step>0 else "left"))
                    continue
                next_w=32 if nxt==count else dimensions(nxt,count)[0]
                destination=3 if step>0 else next_w-4
                entries.append(dict(type="trigger",x=x,y=WALK_Y,elevation=0,
                                    var="VAR_TEMP_0",var_value="0",script=n+label))
                code.append(f"{n}{label}::\n\twarp {map_id(nxt)}, {destination}, {WALK_Y}\n\twaitstate\n\tend\n")
            row=dict(field_template,id=map_id(i),name=n,layout=layout_id(i),connections=con,
                     warp_events=[],coord_events=entries,bg_events=[],object_events=[],show_map_name=False)
            g[group].append(n)
            (scripts/"map.json").write_text(json.dumps(row)+"\n")
            (scripts/"scripts.inc").write_text(f"{n}_MapScripts::\n\t.byte 0\n"+"".join(code))
            includes.append(f'\n\t.include "data/maps/{n}/scripts.inc"\n')
        groups.write_text(json.dumps(g,indent=2)+"\n")
        layouts.write_text(json.dumps(l,indent=2)+"\n")
        events.write_bytes(e0+"".join(includes).encode())
        if distinct:headers.write_bytes(head0+("\n#if !IS_FRLG\n"+"".join(tiles)+"#endif\n").encode())
        yield base
    finally:
        for p,b in ((groups,g0),(layouts,l0),(events,e0),(headers,head0)):p.write_bytes(b)
        for d in reversed(make):
            for f in d.glob("*"):f.unlink()
            d.rmdir()


def build(src,dst,count,include_overflow,distinct,seamless,guard):
    dst.mkdir(exist_ok=True,parents=True)
    with patched_source(src,"emerald",overworld_play=True, warp_grid_guard=guard), shells(src,count,include_overflow,distinct,seamless) as base:
        p=src/"src/main.c"; o=src/"src/overworld.c"
        p.write_text(_one(p.read_text(),"return gXgbaExpansionProof.pressure_state == 2u;",
                          "return TRUE; /* native capacity fixture only */","native capacity map hash"))
        o.write_text(_one(o.read_text(),"SetWarpDestination(MAP_GROUP(MAP_LITTLEROOT_TOWN),\n                           MAP_NUM(MAP_LITTLEROOT_TOWN), WARP_ID_NONE, 10, 4);",
                          "SetWarpDestination(MAP_GROUP(MAP_XGBA_BENCH_000),\n                           MAP_NUM(MAP_XGBA_BENCH_000), WARP_ID_NONE, 10, 8);","capacity test start"))
        main=p.read_text()
        if guard:
            main=_one(main,'#include "global.h"','#include "global.h"\n#include "save.h"',"guard native Save ABI")
            main=_one(main,"        SetMainCallback2(CB2_NewGame);",
                      "        if (LoadGameSave(SAVE_NORMAL) == SAVE_STATUS_EMPTY) SetMainCallback2(CB2_NewGame);",
                      "guard preserves original Continue with valid native Flash")
        anchor="EWRAM_DATA ALIGNED(4) char gXgbaExpansionId[40] = {0};"
        witness=r"""
EWRAM_DATA volatile u32 gXgbaCapacityMetrics[8] = {0};
void XgbaCapacityStageChange(s32 delta)
{
    u32 stage=gXgbaCapacityMetrics[1]+delta;
    gXgbaCapacityMetrics[1]=stage;
    if (stage>gXgbaCapacityMetrics[2]) gXgbaCapacityMetrics[2]=stage;
    if (stage+gXgbaExpansionProof.page_resident>gXgbaCapacityMetrics[3])
        gXgbaCapacityMetrics[3]=stage+gXgbaExpansionProof.page_resident;
}
void XgbaCapacityUpload(u32 kind,u32 bytes)
{
    if (kind<2u || kind>3u) return;
    if (bytes>gXgbaCapacityMetrics[2u+kind]) gXgbaCapacityMetrics[2u+kind]=bytes;
}
"""
        main=_one(main,anchor,anchor+"\n"+witness,"native capacity metadata")
        main=_one(main,"    gXgbaExpansionProof.page_resident = length;","""    gXgbaExpansionProof.page_resident = length;
    if (length>gXgbaCapacityMetrics[0])gXgbaCapacityMetrics[0]=length;
    XgbaCapacityStageChange(0);
""","exact native page peak")
        p.write_text(main)
        f=src/"src/fieldmap.c";field=f.read_text()
        field=_one(field,"struct XgbaGraphicsLease\n{\n    void *data;",
                   """extern void XgbaCapacityStageChange(s32 delta);
extern void XgbaCapacityUpload(u32 kind,u32 bytes);
struct XgbaGraphicsLease
{
    void *data;
    u32 bytes;""","capacity stage lease size")
        field=_one(field,"            Free(sXgbaGraphicsLeases[i].data);",
                   "            XgbaCapacityStageChange(-(s32)sXgbaGraphicsLeases[i].bytes);\n"
                   "            Free(sXgbaGraphicsLeases[i].data);","capacity actual DMA stage release")
        field=_one(field,"    if (!staging)\n        return FALSE;",
                   "    if (!staging)\n        return FALSE;\n    XgbaCapacityStageChange(total);","capacity stage allocation")
        if field.count("        Free(staging);")!=3:raise ValueError("Unexpected stage release paths")
        field=field.replace("        Free(staging);","        XgbaCapacityStageChange(-(s32)total);\n        Free(staging);")
        field=_one(field,"    sXgbaGraphicsLeases[slot].data = staging;","    sXgbaGraphicsLeases[slot].data = staging;\n    sXgbaGraphicsLeases[slot].bytes = total;","capacity DMA ownership")
        field=field.replace("XgbaExpansionSourceTransfer(2u, total);","XgbaCapacityUpload(2u,total), XgbaExpansionSourceTransfer(2u, total);")
        field=field.replace("XgbaExpansionSourceTransfer(3u, total);","XgbaCapacityUpload(3u,total), XgbaExpansionSourceTransfer(3u, total);")
        f.write_text(field)
        subprocess.run(["make","emerald","-j5"],cwd=src,check=True)
        rom=src/"pokeemerald.gba";elf=src/"pokeemerald.elf"
        (dst/"capacity.private.gba").write_bytes(rom.read_bytes())
        (dst/"capacity.private.elf").write_bytes(elf.read_bytes())
    return base


def sidecar(src,dst,base,count,include_overflow,subcount):
    resources=[]
    filename="capacity-"+str(subcount)+".private.bin"
    with (dst/filename).open("wb") as f:
        f.seek(START)
        def add(id,raw):
            resources.append(dict(id=id,offset=f.tell(),length=len(raw),sha256=sha256(raw).hexdigest()))
            f.write(raw)
        add(BOOTID,BOOT)
        ps,ss=tileset(src,"p"),tileset(src,"s")
        for i in range(subcount):
            w,h=(32,204) if i==count else dimensions(i,count)
            for k,b in (("m",smap(w,h,i,True)),("p",shaped_tiles(ps,i)),("s",shaped_tiles(ss,i))):
                for j in range(0,len(b),PAGE):
                    add(f"rhh.{k}.{base+i:04x}.{j//PAGE:02x}",b[j:j+PAGE])
    document=dict(format="xgba-resource-manifest",version=1,source_identity=dict(id="rhh-native-capacity",
                               sha256=sha256((dst/"capacity.private.gba").read_bytes()).hexdigest()),
                               data_file=filename,resources=resources)
    path=dst/("capacity-"+str(subcount)+".private.json")
    path.write_text(json.dumps(document,indent=2)+"\n")
    return path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--count",type=int,default=24);p.add_argument("--overflow",action="store_true");p.add_argument("--shared-primary",action="store_true")
    p.add_argument("--seamless",action="store_true",help="separate intentional compatibility reproduction")
    p.add_argument("--guard",action="store_true")
    a=p.parse_args();src,dst=a.source.resolve(),a.output.resolve()
    if not 8<=a.count<=64: p.error("bounded active map count is 8–64")
    base=build(src,dst,a.count,a.overflow,not a.shared_primary,a.seamless,a.guard)
    meta=dict(first=base,count=a.count,overflow=a.overflow)
    for n in sorted({4,8,a.count,a.count+int(a.overflow)}):sidecar(src,dst,base,a.count,a.overflow,n)
    (dst/"identity.json").write_text(json.dumps(meta)+"\n")
    print(meta)
if __name__=="__main__":main()
