"""Measured-capacity automatically spilled Porymap grid proof, pinned Emerald."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

from xgba_expansion_map_pages import PAGE, ROOT_TAG_SHA, WINDOW, safe_source_path
from xgba_expansion_source_adapter import _one, patched_source
from xgba_porymap_creator import changed_paths, read, read_plan, read_registry, need, sha
from xgba_porymap_snapshot import creator_snapshot

ROM_START=0x08000000
STUB=b"\0\0\0\0"


@dataclass(frozen=True)
class Grid:
    index: int
    map_id: str|None
    path: str
    width: int
    height: int
    payload: bytes

    @property
    def cost(self):
        # The pinned assembler aligns each layout struct immediately after .incbin.
        return (len(self.payload)+3)//4*4-len(STUB)


def discover(project, *, cedar_native_guide=False):
    head=subprocess.check_output(["git","-C",str(project),"rev-parse","HEAD"],text=True).strip()
    need(head==ROOT_TAG_SHA,"unverified Porymap project commit")
    old=json.loads(subprocess.check_output(["git","-C",str(project),"show","HEAD:data/layouts/layouts.json"]))["layouts"]
    selected=read(project,"data/layouts/layouts.json")["layouts"]
    need(len(selected)>len(old) and len(selected)<65536,"expected append-only authored layouts")
    need([x["id"] for x in old]==[x["id"] for x in selected[:len(old)]],"existing layout IDs were renumbered")
    need(len({x["id"] for x in selected})==len(selected),"duplicate layout ID")
    groups=read(project,"data/maps/map_groups.json")
    base_groups=json.loads(subprocess.check_output(["git","-C",str(project),"show","HEAD:data/maps/map_groups.json"]))
    order=base_groups["group_order"]
    need(groups["group_order"][:len(order)]==order,"existing map groups were renumbered")
    for key in order:
        entries=base_groups[key]
        need(groups[key][:len(entries)]==entries,"existing map IDs were renumbered: "+key)
    registry=read_registry(project)
    bindings=defaultdict(list)
    for g,n,record in registry[0].values():
        if g>=len(order) or n>=len(base_groups[order[g]]):
            need(g<128 and n<128,"new map exceeds Emerald’s signed warp range: "+record["id"])
        bindings[record["layout"]].append((g,n,record))
    grids=[]
    paths=Counter(item["blockdata_filepath"] for item in selected)
    for i,row in enumerate(selected[len(old):],len(old)+1):
        width,height=row["width"],row["height"]
        path=row["blockdata_filepath"]
        if (row["layout_version"]!="emerald" or type(width) is not int or type(height) is not int
            or width<=0 or height<=0 or (width+15)*(height+14)>10240 or width*height*2>PAGE
            or paths[path]!=1):
            continue
        records=bindings.get(row["id"],[])
        if len(records)>1:
            continue
        map_id=None
        if records:
            g,n,record=records[0]
            if record.get("map_type")!="MAP_TYPE_INDOOR":
                continue
            dialogue = row.get("secondary_tileset") == (
                "gTileset_XgbaArt_" + record["id"].removeprefix("MAP_XGBA_"))
            try:
                read_plan(project,record["id"],i,(g,n), quest=(
                    cedar_native_guide and record["id"] == "MAP_XGBA_CEDAR_ROOM"),
                    dialogue=dialogue, registry=registry)
            except (ValueError, TypeError, KeyError) as exc:
                if dialogue:
                    raise ValueError(f'{record["id"]}: {exc}') from exc
                if not isinstance(exc, ValueError):
                    raise
                continue
            map_id=record["id"]
        payload=safe_source_path(project,path).read_bytes()
        need(len(payload)==width*height*2,"authored grid dimensions mismatch: "+path)
        need(len(payload)>len(STUB) and any(payload),"empty or sub-stub authored grid: "+path)
        grids.append(Grid(i,map_id,path,width,height,payload))
    need(bool(grids),"no eligible appended Emerald grids")
    return sorted(grids,key=lambda x:(-x.cost,x.index))


def decide(grids, fixed):
    need(0<fixed<=WINDOW,"nonspillable ROM payload alone exceeds 32 MiB")
    used=fixed
    resident=[]
    spill=[]
    for entry in grids:
        if spill or used+entry.cost>WINDOW:
            spill.append(entry)
        else:
            resident.append(entry)
            used+=entry.cost
    return resident,spill,used


def linked_payload(elf):
    raw=elf.read_bytes()
    need(raw[:6]==b"\x7fELF\x01\x01","expected little-endian ELF32")
    off,=struct.unpack_from("<I",raw,28)
    size,count=struct.unpack_from("<HH",raw,42)
    need(size>=32 and off+size*count<=len(raw),"invalid ELF program table")
    lmas=[]
    for i in range(count):
        typ,pos,vaddr,lma,filesz,_=struct.unpack_from("<6I",raw,off+i*size)
        if typ==1 and filesz and ROM_START<=lma<ROM_START+2*WINDOW:
            need(pos+filesz<=len(raw),"invalid ROM load segment")
            lmas.append(lma+filesz-ROM_START)
    need(bool(lmas),"ELF has no cartridge loads")
    return max(lmas)


def native_changes(field,avatar,ids,links,secondary_slots=(),shared_lab=None):
    old_copy="    InitBackupMapLayoutData(mapLayout->map, mapLayout->width, mapLayout->height);"
    old_fallback="    InitBackupMapLayoutData(layout->map, layout->width, layout->height);"
    need(field.count(old_copy)==1 and field.count(old_fallback)==1,"pinned XGBA copy checkpoints drifted")
    field=field.replace(old_copy,"    if (!XgbaAutoIsSpill(mapLayout))\n    "+old_copy)
    field=field.replace(old_fallback,"    if (!XgbaAutoIsSpill(layout))\n    "+old_fallback)
    # Fixed-size table allows the measuring link and real link to share ROM overhead.
    declaration="static bool8 XgbaAutoIsSpill(const struct MapLayout *layout);\n"
    field=_one(field,"static bool8 XgbaExpansionTryMapCopy(const struct MapLayout *layout)",declaration+
               "static bool8 XgbaExpansionTryMapCopy(const struct MapLayout *layout)","auto spill prototype")
    field=_one(field,'#include "global.h"','#include "global.h"\n#include "constants/maps.h"',"auto spill region constants")
    body=r"""
static const u16 sXgbaAutoSpillIds[] = { @IDS@ };
static const u16 sXgbaAutoIngressKeys[] = { @LINKS@ };
bool8 XgbaAutoNeedsIngressProbe(u8 group, u8 number)
{
    u32 i;
    u16 key = (group << 8) | number;
    for (i = 0; i < ARRAY_COUNT(sXgbaAutoIngressKeys); ++i)
        if (sXgbaAutoIngressKeys[i] != 0xFFFFu && sXgbaAutoIngressKeys[i] == key)
            return TRUE;
    return FALSE;
}
static bool8 XgbaAutoIsSpill(const struct MapLayout *layout)
{
    u32 i;
    for (i = 0; i < ARRAY_COUNT(sXgbaAutoSpillIds); ++i)
        if (sXgbaAutoSpillIds[i] && GetMapLayout(sXgbaAutoSpillIds[i]) == layout)
            return TRUE;
    return FALSE;
}
bool8 XgbaAutoGridAvailable(const struct MapHeader *header)
{
    char base[20], page[XGBA_FIELD_ID_SIZE];
    u32 length, received;
    const struct MapLayout *layout;
    if (!header || !(layout = header->mapLayout))
        return FALSE;
@SECONDARY_CHECK@    if (!XgbaAutoIsSpill(layout))
        return TRUE;
    if (!header->mapLayoutId || GetMapLayout(header->mapLayoutId) != layout
        || layout->width <= 0 || layout->height <= 0
        || (u32)layout->width > (XGBA_FIELD_CHUNK / 2u) / (u32)layout->height)
        return FALSE;
    length = (u32)layout->width * (u32)layout->height * 2u;
    XgbaExpansionMakeLayoutId(base, 'm', header->mapLayoutId);
    if (!XgbaExpansionChunkId(page, base, 0u))
        return FALSE;
    received = XgbaExpansionPageAcquire(page, length);
    XgbaExpansionPageRelease();
    return received == length;
}

""".replace("@IDS@",",".join(map(str,ids))).replace("@LINKS@",",".join(links))
    if shared_lab:
        need(not secondary_slots, "cannot mix shared Lab and room art")
        marker="    XgbaExpansionMakeLayoutId(sXgbaAutoSecondaryId, 's', id);"
        field=_one(field,marker,marker+f"\n    if (header->mapLayout->secondaryTileset == GetMapLayout({shared_lab.index}u)->secondaryTileset)\n        XgbaExpansionMakeLayoutId(sXgbaAutoSecondaryId, 's', {shared_lab.index}u);","shared Lab route")
    if secondary_slots or shared_lab:
        layout_matches=" || ".join(f"sXgbaMapLayout == GetMapLayout({slot}u)" for slot in secondary_slots) if not shared_lab else f"tileset == GetMapLayout({shared_lab.index}u)->secondaryTileset"
        field=_one(field, '#include "constants/maps.h"',
                   '#include "constants/maps.h"\n#include "decompress.h"', "Cedar tiles decompressor")
        bounded=f"""        if ({layout_matches})
        {{
            /* Lab uses the pinned Emerald Smol compression, not a GBA LZ77 header. */
            if (GetDecompressedDataSize(tileset->tiles) != 16000u || total < 16000u)
                return FALSE;
            total = 16000u;
        }}
        else
        {{
"""
        fallback = """        const u8 *header = (const u8 *)tileset->tiles;
        u32 size = (u32)header[1] | ((u32)header[2] << 8) | ((u32)header[3] << 16);
        if (header[0] != 0x10u || !size || size > total || (size & 31u))
            return FALSE;
        total = size;"""
        field=_one(field,fallback,bounded+"\n".join("    "+line for line in fallback.splitlines())+
                   "\n        }","Cedar tiles Smol reader")
    header_matches=" || ".join(f"header->mapLayoutId == {slot}u" for slot in secondary_slots)
    if shared_lab:
        header_matches=f"layout->secondaryTileset == GetMapLayout({shared_lab.index}u)->secondaryTileset"
    secondary_check=r"""
    if (@SECONDARY@)
    {
        XgbaExpansionMakeLayoutId(base, 's', @SECONDARY_SLOT@);
        if (!XgbaExpansionChunkId(page, base, 0u))
            return FALSE;
        received = XgbaExpansionPageAcquire(page, 16000u);
        length = XgbaExpansionPageResidentBytes();
        XgbaExpansionPageRelease();
        if (received != 16000u || length != 16000u)
            return FALSE;
    }
""".replace("@SECONDARY@",header_matches).replace("@SECONDARY_SLOT@",str(shared_lab.index)+"u" if shared_lab else "header->mapLayoutId") if secondary_slots or shared_lab else ""
    body=body.replace("@SECONDARY_CHECK@",secondary_check)
    field=_one(field,"static inline u16 GetBorderBlockAt(int x, int y)",body+
               "static inline u16 GetBorderBlockAt(int x, int y)","auto spill preflight")
    sig="static s8 GetWarpEventAtPosition(struct MapHeader *, u16, u16, u8);"
    avatar=_one(avatar,sig,"extern bool8 XgbaAutoGridAvailable(const struct MapHeader *);\n"
                 "extern bool8 XgbaAutoNeedsIngressProbe(u8 group, u8 number);\n"+sig,
                "auto spill ingress prototype")
    orig="            if (warpEvent->elevation == elevation || warpEvent->elevation == ELEVATION_TRANSITION)\n                return i;"
    avatar=_one(avatar,orig,"""            if (warpEvent->elevation == elevation || warpEvent->elevation == ELEVATION_TRANSITION)
            {
                if (XgbaAutoNeedsIngressProbe(warpEvent->mapGroup, warpEvent->mapNum)
                 && !XgbaAutoGridAvailable(Overworld_GetMapHeaderByGroupAndId(warpEvent->mapGroup, warpEvent->mapNum)))
                    return WARP_ID_NONE;
                return i;
            }""","automatic spill ingress")
    return field,avatar


@contextmanager
def stage_build(project,grids,spill,cold_recovery=False,secondary=(),shared_lab=None):
    spill_ids={e.index for e in spill}
    paths=[project/"src"/n for n in ("fieldmap.c","field_control_avatar.c")]
    initial=[p.read_text() for p in paths]
    secondary_slots=tuple(sheet.index for sheet in secondary)
    links=[f"((MAP_GROUP({x.map_id})<<8)|MAP_NUM({x.map_id}))" if x.index in spill_ids or x.index in secondary_slots else "0xFFFFu"
            for x in grids if x.map_id] or ["0xFFFFu"]
    if shared_lab:
        links += [f"((MAP_GROUP({ident})<<8)|MAP_NUM({ident}))" for ident in shared_lab.links]
    generated=native_changes(*initial,[x.index if x.index in spill_ids else 0 for x in grids],links,secondary_slots,
                             **({"shared_lab":shared_lab} if shared_lab else {}))
    if cold_recovery:
        from xgba_porymap_cold_recovery import patch_cold_continue
        paths.append(project/"src"/"overworld.c")
        initial.append(paths[-1].read_text())
        field, overworld=patch_cold_continue(generated[0],initial[-1])
        generated=(field,generated[1],overworld)
    try:
        for p,s in zip(paths,generated):
            p.write_text(s)
        for grid in spill:
            p=project/grid.path
            need(p.read_bytes()==grid.payload,"source grid changed during build")
            p.write_bytes(STUB)
        if shared_lab:
            from xgba_porymap_shared_lab import blank_for_link
            with blank_for_link(project):
                yield
        else:
            yield
    finally:
        for p,s in zip(paths,initial):
            p.write_text(s)
        for grid in spill:
            (project/grid.path).write_bytes(grid.payload)


def compile_cart(project,grids,spill,jobs,cold_recovery=False,secondary=(),shared_lab=None):
    with patched_source(project,"emerald"),stage_build(project,grids,spill,cold_recovery,secondary,
            **({"shared_lab":shared_lab} if shared_lab else {})):
        subprocess.run(["make","emerald",f"-j{jobs}"],cwd=project,check=True)
    return linked_payload(project/"pokeemerald.elf")


def emit(project,output,fixed,resident,spill,final,predicted,secondary=(), *, placement=None, actual_resident=None, grids_only=None):
    # The output lock is independent of the project lock: two projects can
    # target the same destination. Stage on the destination filesystem.
    output=output.resolve()
    with build_lock(output, kind="output"):
        need(not output.exists(),"choose a fresh output directory")
        output.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".xgba-publish-",dir=output.parent) as tmp:
            staged=Path(tmp)/"bundle"
            stats=_emit_bundle(project,staged,fixed,resident,spill,final,predicted,secondary,
                               placement=placement,actual_resident=actual_resident,grids_only=grids_only)
            from xgba_creator_bundle import verify_bundle
            verify_bundle(staged)
            need(not output.exists(),"output appeared during publication")
            staged.rename(output)
            return stats


def _emit_bundle(project,output,fixed,resident,spill,final,predicted,secondary=(), *, placement=None, actual_resident=None, grids_only=None):
    output.mkdir()
    rom=(project/"pokeemerald.gba").read_bytes()
    need(0<final<=len(rom)<=WINDOW,"invalid linked ROM size")
    (output/"creator.gba").write_bytes(rom)
    entries=[]
    with (output/"creator-grid.bin").open("xb") as f:
        for grid in spill:
            need(grid.payload not in rom,"a spilled cartridge payload still exists in the ROM")
            at=f.tell()
            f.write(grid.payload)
            entries.append(dict(id=f"rhh.m.{grid.index:04x}.00",offset=at,logical_offset=WINDOW+at,
                                length=len(grid.payload),sha256=sha(grid.payload),map_id=grid.map_id))
        for sheet in secondary:
            need(sheet.payload not in rom,"external secondary tile payload still exists in the ROM")
            at=f.tell()
            f.write(sheet.payload)
            entries.append(dict(id=f"rhh.s.{sheet.index:04x}.00",offset=at,logical_offset=WINDOW+at,
                                length=len(sheet.payload),sha256=sha(sheet.payload),map_id=sheet.map_id))
    metadata=dict(format="xgba-resource-manifest",version=1,
                  source_identity=dict(id="rhh-emerald-expansion-1.17.2",sha256=sha(rom)),
                  data_file="creator-grid.bin",resources=entries)
    (output/"creator-grid.json").write_text(json.dumps(metadata,indent=2)+"\n")
    stats=dict(window_bytes=WINDOW,measured_fixed_linked_bytes=fixed,
               measured_post_spill_bytes=final,estimated_post_spill_bytes=predicted,
               would_be_linked_bytes_without_any_spill=(fixed+sum(x.cost for x in resident+spill)) if spill else final,
               retained_grid_count=len(resident),spilled_grid_count=len(spill),
               sidecar_physical_bytes=(output/"creator-grid.bin").stat().st_size,
               spilled_linked_rooms=[r for r in entries if r["id"].startswith("rhh.m.") and r["map_id"]])
    if placement is not None:
        stats["grid_placement"]=placement
    if actual_resident is not None:
        need(0<actual_resident<=WINDOW, "baseline all-resident ROM does not fit")
        stats.update(measured_all_resident_linked_bytes=actual_resident,
                     measured_all_resident_free_bytes=WINDOW-actual_resident,
                     measured_external_free_bytes=WINDOW-final,
                     measured_free_space_gain_bytes=actual_resident-final)
        stats["would_be_linked_bytes_without_any_spill"]=actual_resident
    if grids_only is not None:
        need(0<grids_only<=WINDOW and actual_resident is not None, "invalid grids-only baseline")
        stats.update(measured_grids_only_linked_bytes=grids_only,
                     measured_lab_additional_gain_bytes=grids_only-final)
    if secondary:
        stats["external_secondary_bytes"]=sum(len(sheet.payload) for sheet in secondary)
        stats["external_secondary_room"]=", ".join(sheet.map_id for sheet in secondary)
        for sheet in secondary:
            if sheet.map_id == "MAP_XGBA_CEDAR_ROOM":
                stats["cedar_secondary_bytes"]=len(sheet.payload)
    (output/"overflow-proof.json").write_text(json.dumps(stats,indent=2)+"\n")
    return stats



@contextmanager
def build_lock(root, *, kind="source"):
    """Keep cooperating invocations from racing a source or destination."""
    lock_root = Path(tempfile.gettempdir()) / f"xgba-build-locks-{os.getuid()}"
    lock_root.mkdir(mode=0o700, exist_ok=True)
    need(lock_root.stat().st_uid == os.getuid() and not lock_root.is_symlink(),
         "invalid creator build lock directory")
    key = sha(os.fsencode(root.resolve()))
    path = lock_root / (key if kind == "source" else "output-" + key)
    with path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            message = ("this output is already being published; retry after it finishes"
                       if kind == "output" else "this source project is already building; retry after it finishes")
            raise ValueError(message) from exc
        yield

def reviewed_preexternalize(project, grids):
    """Strict first template gate: linked, append-owned indoor rooms only.

    Original retail layouts and engine source remain resident. No empty
    storage galleries, shared/dynamic layouts, or new direct-pointer callers.
    The normal discovery gate has already checked every candidate's reciprocal
    warps, event template, unique source grid and bounded dimensions.
    """
    need(bool(grids) and all(
        x.map_id is not None and re.fullmatch(r"MAP_XGBA_[A-Z][A-Z0-9_]*", x.map_id)
        for x in grids), "pre-externalized template supports only reviewed linked MAP_XGBA rooms")
    selected = read(project, "data/layouts/layouts.json")["layouts"]
    old = json.loads(subprocess.check_output(
        ["git", "-C", str(project), "show", "HEAD:data/layouts/layouts.json"]))["layouts"]
    need(len(selected)-len(old)==len(grids),
         "pre-externalized template has an unsupported appended layout; keep it resident with normal build")
    registry=read_registry(project)[0]
    authored_scripts={f'data/maps/{registry[g.map_id][2]["name"]}/scripts.inc' for g in grids}
    for path in changed_paths(project):
        first=path.split("/",1)[0]
        is_code=(first in {"src","include","asm","tools"} or
                 path.startswith("ld_script") or path == "Makefile" or path.endswith(".mk"))
        is_script=path.startswith("data/") and path.endswith((".s",".inc",".c",".h"))
        need(not is_code and (not is_script or path in authored_scripts or path=="data/event_scripts.s"),
             "pre-externalized template refuses unreviewed code/script change: "+path)
    # New map scripts may be included, but do not modify any base script
    # assembly or introduce a novel route to an authored layout.
    old_events=subprocess.check_output(
        ["git","-C",str(project),"show","HEAD:data/event_scripts.s"],text=True)
    present=safe_source_path(project,"data/event_scripts.s").read_text()
    includes={f'.include "{path}"' for path in authored_scripts}
    lines=[line.strip() for line in present.splitlines() if line.strip()]
    need(all(lines.count(line)==1 for line in includes), "authored map scripts must be registered exactly once")
    base=[line.strip() for line in old_events.splitlines() if line.strip()]
    need([line for line in lines if line not in includes]==base,
         "pre-externalized template refuses changes to original event script assembly")


def build_bundle(source, output, *, jobs=4, cold_recovery=False, cedar_native_guide=False,
                 external_cedar_tiles=False, external_gallery_tiles=False,
                 preexternalize_grids=False, measure_resident=False, preexternalize_lab=False):
    """Build a saved project without modifying its authoring tree."""
    need(not preexternalize_lab or preexternalize_grids, "shared Lab requires pre-externalized grids")
    need(not measure_resident or preexternalize_grids,
         "resident measurement requires pre-externalized grid placement")
    need(not preexternalize_grids or cold_recovery,
         "pre-externalized grids require cold Continue recovery")
    root=source.resolve()
    out=output.resolve()
    need(not out.exists() and not out.is_relative_to(root),"choose a fresh output outside the source project")
    with build_lock(root), creator_snapshot(root) as (snapshot, check_current):
        from xgba_porymap_room_art import lower
        grids=discover(snapshot, cedar_native_guide=cedar_native_guide)
        if preexternalize_grids:
            reviewed_preexternalize(snapshot, grids)
        editor_sheets=lower(snapshot, grids)
        # A real native measuring link with 4-byte source stubs for every candidate.
        # This probe is never booted or published. Full grids remain in authoring files.
        secondary=()
        if editor_sheets or external_cedar_tiles or external_gallery_tiles:
            need(cold_recovery,"external graphics require cold Continue recovery")
            from xgba_creator_bundle import MAX_SECONDARY_ROOMS
            from xgba_porymap_cedar_tiles import CEDAR_MAP, GALLERY_MAP, prepare_tiles
            requested = dict.fromkeys(room for room, enabled in
                                      ((CEDAR_MAP, external_cedar_tiles), (GALLERY_MAP, external_gallery_tiles))
                                      if enabled or room in editor_sheets)
            requested.update(editor_sheets)
            need(len(requested) <= MAX_SECONDARY_ROOMS, "a bundle can contain at most two room art sheets")
            secondary=tuple(sheet for room, editor_sheet in requested.items()
                            if (sheet := prepare_tiles(snapshot,grids,room,editor_sheet=editor_sheet)) is not None)
        lab = None
        if preexternalize_lab:
            need(not editor_sheets and not external_cedar_tiles and not external_gallery_tiles,
                 "shared Lab cannot be mixed with individual room art")
            from xgba_porymap_shared_lab import prepare
            lab = prepare(snapshot,grids)
        if preexternalize_grids:
            # The baseline is an actual normal link, not padded ROM length.
            # Do not require the baseline in later enlarged projects; only use
            # it when measuring an initially all-resident starter template.
            actual_resident=(compile_cart(snapshot,grids,[],jobs,cold_recovery,secondary)
                             if measure_resident else None)
            if actual_resident is not None:
                need(0<actual_resident<=WINDOW,"all-resident baseline exceeds the 32 MiB window")
            # Native source guards are installed by stage_build before its
            # temporary incbin stubs. This first link is the real output.
            grids_only=(compile_cart(snapshot,grids,grids,jobs,cold_recovery,secondary)
                        if lab and measure_resident else None)
            fixed=compile_cart(snapshot,grids,grids,jobs,cold_recovery,secondary,
                               **({"shared_lab":lab} if lab else {}))
            need(0<fixed<=WINDOW,"nonspillable ROM payload alone exceeds 32 MiB")
            check_current()
            return emit(snapshot,out,fixed,[],grids,fixed,fixed,secondary+((lab,) if lab else ()),
                        placement="pre-externalized-reviewed-grids-and-lab" if lab else "pre-externalized-reviewed-grids",
                        actual_resident=actual_resident,
                        **({"grids_only":grids_only} if grids_only is not None else {}))
        fixed=compile_cart(snapshot,grids,grids,jobs,cold_recovery,secondary)
        resident,spill,predicted=decide(grids,fixed)
        final=compile_cart(snapshot,grids,spill,jobs,cold_recovery,secondary)
        # With no grids external, the actual all-resident link establishes
        # capacity directly. In very small projects GCC folds away the now
        # empty spill table and its callers, changing code size as well.
        if not spill:
            need(0<final<=WINDOW,"all-resident ROM exceeds the 32 MiB cartridge window")
            predicted=final
        else:
            need(abs(final-predicted)<=32 and final<=WINDOW,
                 "ROM link differed materially from the fixed-footprint spill plan")
        check_current()
        return emit(snapshot,out,fixed,resident,spill,final,predicted,secondary)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True,help="saved Porymap-format authoring Git project")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--jobs",type=int,default=4)
    p.add_argument("--cold-recovery",action="store_true")
    p.add_argument("--cedar-native-guide",action="store_true",
                   help="allow the verified Cedar guide shape; keep its map events and scripts resident")
    a=p.parse_args()
    stats=build_bundle(a.source,a.output,jobs=a.jobs,cold_recovery=a.cold_recovery,
                       cedar_native_guide=a.cedar_native_guide)
    print(json.dumps(stats,indent=2))


if __name__=="__main__":
    main()
