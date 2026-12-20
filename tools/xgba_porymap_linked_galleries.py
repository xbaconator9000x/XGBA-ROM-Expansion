"""Author an original connected gallery network to test real creator overflow."""
import argparse
import json
from pathlib import Path
import shutil
import struct

from xgba_expansion_map_pages import ROOT_TAG_SHA, WINDOW, safe_source_path
from xgba_porymap_dense_pack import gallery,WIDTH,HEIGHT
from xgba_porymap_fixture import MAP, MAP_ID, change as cedar
from xgba_porymap_overflow_fixture import add_native_guide
from xgba_porymap_creator import read, need, sha
import subprocess

COUNT = 3000
WARP_TILE = 0x0206
GALLERY_WARPS = (39, 47)
CEDAR_WARPS = (1, 11)
GROUP_SIZE = 100


def gallery_name(i):
    return f"XgbaGallery{i:04d}"


def gallery_id(i):
    return f"MAP_XGBA_GALLERY_{i:04d}"


def warp(x,y,dest,slot):
    return dict(x=x,y=y,elevation=0,dest_map=dest,dest_warp_id=str(slot))


def generate(project, count=COUNT):
    head=subprocess.check_output(["git","-C",str(project),"rev-parse","HEAD"], text=True).strip()
    need(head==ROOT_TAG_SHA,"expected a pinned Emerald Expansion authoring checkout")
    need(2<=count<=COUNT,"choose 2 to 3000 linked galleries")
    cedar(project)
    add_native_guide(project)
    layout_path=project/"data/layouts/layouts.json"
    group_path=project/"data/maps/map_groups.json"
    scripts_path=project/"data/event_scripts.s"
    cedar_map=project/f"data/maps/{MAP}/map.json"
    groups=json.loads(group_path.read_text())
    layouts=json.loads(layout_path.read_text())
    prototype=layouts["layouts"][-1]
    room=json.loads(cedar_map.read_text())
    # Both ends of the reciprocal chain connect directly to Cedar. You can
    # reach the late-pack gallery without walking through thousands of rooms.
    room["warp_events"] += [warp(CEDAR_WARPS[0],12,gallery_id(0),0),
                            warp(CEDAR_WARPS[1],12,gallery_id(count-1),1)]
    cedar_map.write_text(json.dumps(room,indent=2)+"\n")
    cedar_grid=project/prototype["blockdata_filepath"]
    raw=bytearray(cedar_grid.read_bytes())
    for x in CEDAR_WARPS:struct.pack_into("<H",raw,2*(12*13+x),WARP_TILE)
    cedar_grid.write_bytes(raw)
    includes=[]
    for i in range(count):
        name=gallery_name(i)
        group_key=f"gMapGroup_XgbaGalleries{i//GROUP_SIZE:02d}"
        if i%GROUP_SIZE==0:
            groups["group_order"].append(group_key)
            groups[group_key]=[]
        groups[group_key].append(name)
        layout=f"LAYOUT_XGBA_GALLERY_{i:04d}"
        stem=Path("data/layouts")/name
        (project/stem).mkdir()
        layout_row=dict(prototype,id=layout,name=name+"_Layout",width=WIDTH,height=HEIGHT,
                        border_filepath=(stem/"border.bin").as_posix(),
                        blockdata_filepath=(stem/"map.bin").as_posix())
        shutil.copyfile(project/prototype["border_filepath"],project/layout_row["border_filepath"])
        data=bytearray(gallery(i))
        for x in GALLERY_WARPS: struct.pack_into("<H",data,2*((HEIGHT-1)*WIDTH+x),WARP_TILE)
        (project/layout_row["blockdata_filepath"]).write_bytes(data)
        layouts["layouts"].append(layout_row)
        maps=Path("data/maps")/name
        (project/maps).mkdir()
        row=dict(room,id=gallery_id(i),name=name,layout=layout,object_events=[],
                 warp_events=[warp(GALLERY_WARPS[0],HEIGHT-1,MAP_ID if i==0 else gallery_id(i-1),1),
                              warp(GALLERY_WARPS[1],HEIGHT-1,MAP_ID if i==count-1 else gallery_id(i+1),
                                   2 if i==count-1 else 0)])
        (project/maps/"map.json").write_text(json.dumps(row,indent=2)+"\n")
        (project/maps/"scripts.inc").write_text(f"{name}_MapScripts::\n\t.byte 0\n")
        includes.append(f'\t.include "{(maps/"scripts.inc").as_posix()}"')
    group_path.write_text(json.dumps(groups,indent=2)+"\n")
    layout_path.write_text(json.dumps(layouts,indent=2)+"\n")
    scripts_path.write_text(scripts_path.read_text()+"\n"+"\n".join(includes)+"\n")


def audit(bundle, project, count=COUNT):
    from xgba_creator_bundle import verify_bundle
    info=verify_bundle(bundle)
    rows=read(bundle,"creator-grid.json")["resources"]
    expected={gallery_id(i) for i in range(count)}|{MAP_ID}
    need(info.external_bytes>WINDOW,"linked gallery sidecar did not exceed 32 MiB")
    need(len({r["sha256"] for r in rows})==len(rows),"linked pack has duplicate grid bytes")
    need(all(r["map_id"] in expected for r in rows),"sidecar contains a grid with no authored route")
    late=next((r for r in rows if r["map_id"]==gallery_id(count-1)),None)
    need(late is not None and late["offset"]>WINDOW,"the last reachable gallery is not beyond 32 MiB")
    groups=read(project,"data/maps/map_groups.json")
    maps={}
    for g,group in enumerate(groups["group_order"]):
        for n,name in enumerate(groups[group]):
            m=read(project,f"data/maps/{name}/map.json")
            if m["id"] in expected:
                need(g<128 and n<128,"linked map exceeds Emerald’s signed warp range: "+m["id"])
                maps[m["id"]]=m
    need(maps.keys()==expected,"the generated gallery source is incomplete")
    layouts={row["id"]:row for row in read(project,"data/layouts/layouts.json")["layouts"]}
    for record in rows:
        room=record["map_id"]
        need(room in maps,"external grid has no matching authored map")
        layout=layouts[maps[room]["layout"]]
        authored=safe_source_path(project,layout["blockdata_filepath"]).read_bytes()
        need(len(authored)==record["length"] and sha(authored)==record["sha256"],
             "pack differs from authored source: "+room)
    seen, pending=set(),[MAP_ID]
    while pending:
        ident=pending.pop()
        if ident in seen: continue
        seen.add(ident)
        for slot,w in enumerate(maps[ident]["warp_events"]):
            dest=w["dest_map"]
            if dest not in expected:continue
            back=maps[dest]["warp_events"][int(w["dest_warp_id"])]
            need(back["dest_map"]==ident and int(back["dest_warp_id"])==slot,"broken gallery return")
            pending.append(dest)
    need(seen==expected, "the gallery network has unreachable rooms")
    return dict(actual_pack_bytes=info.external_bytes, distinct_external_grids=info.grid_count,
                linked_rooms=len(seen), late_gallery=late)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path,help="disposable checkout of the pinned Emerald source")
    parser.add_argument("--galleries",type=int,default=COUNT)
    parser.add_argument("--audit-bundle",type=Path)
    args=parser.parse_args()
    try:
        if args.audit_bundle is None:generate(args.project,args.galleries)
        else:print(json.dumps(audit(args.audit_bundle,args.project,args.galleries),indent=2))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1,f"XGBA: {exc}\n")
