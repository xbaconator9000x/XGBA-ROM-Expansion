#!/usr/bin/env python3
"""Link one Porymap-authored Emerald room whose grid is external."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import re
import subprocess
import os
import tempfile

from xgba_expansion_map_pages import ROOT_TAG_SHA, START, WINDOW, PAGE, safe_source_path
from xgba_expansion_source_adapter import patched_source
from xgba_porymap_native import stage_ingress
from xgba_porymap_gift_recipe import ID as GIFT_ID, PATH as GIFT_PATH, gift_bytes

MAP = re.compile(r"MAP_[A-Z0-9_]+")
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def json_pairs(pairs):
    output = {}
    for key, value in pairs:
        need(key not in output, f"duplicate JSON key: {key}")
        output[key] = value
    return output


def read(root, path):
    return json.loads(safe_source_path(root, path).read_text(encoding="utf-8"), object_pairs_hook=json_pairs)


def index(v):
    need(type(v) is int or (type(v) is str and re.fullmatch(r"0|[1-9][0-9]{0,2}", v)), f"invalid warp index {v!r}")
    v = int(v)
    need(0 <= v < 127, f"warp index outside native range: {v}")
    return v


@dataclass(frozen=True)
class Plan:
    map_id: str
    group: int
    number: int
    layout: int
    width: int
    height: int
    path: Path
    grid: bytes
    ingress: tuple
    authored_files: tuple = ()


def read_registry(source):
    head = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    need(head == ROOT_TAG_SHA, f"unverified Emerald base {head}")
    groups = read(source, "data/maps/map_groups.json")
    order = groups["group_order"]
    need(len(set(order)) == len(order) < 255, "invalid map groups")
    entries = {}
    for group, key in enumerate(order):
        need(len(groups[key]) < 255, "map group too large")
        for number, name in enumerate(groups[key]):
            need(NAME.fullmatch(name), f"invalid map directory {name}")
            row = read(source, f"data/maps/{name}/map.json")
            ident = row["id"]
            need(MAP.fullmatch(ident) and row["name"] == name and ident not in entries, f"inconsistent map {name}")
            entries[ident] = (group, number, row)
    layouts = read(source, "data/layouts/layouts.json")["layouts"]
    by_layout = defaultdict(list)
    for i, row in enumerate(layouts, 1):
        by_layout[row["id"]].append((i, row))
    inbound, connections = defaultdict(list), defaultdict(set)
    for ident, (_, _, row) in entries.items():
        for i, warp in enumerate(row.get("warp_events") or []):
            inbound[warp.get("dest_map")].append((ident, i, warp.get("dest_warp_id")))
        for conn in row.get("connections") or []:
            connections[conn.get("map")].add(ident)
    layout_use = Counter(r["layout"] for _, _, r in entries.values())
    paths = Counter((source / e["blockdata_filepath"]).resolve() for e in layouts)
    return entries, by_layout, inbound, connections, layout_use, paths


FACING = {"MOVEMENT_TYPE_FACE_DOWN", "MOVEMENT_TYPE_FACE_UP",
          "MOVEMENT_TYPE_FACE_LEFT", "MOVEMENT_TYPE_FACE_RIGHT"}
DIALOGUE_TEXT = re.compile(r'\.string "[A-Za-z0-9 ,.!?\x27-]{1,28}(?:\\n[A-Za-z0-9 ,.!?\x27-]{1,28})?\$"')


def validate_room_dialogue(name, obj, lines, width, height, grid):
    fields = {"graphics_id", "x", "y", "elevation", "movement_type",
              "movement_range_x", "movement_range_y", "trainer_type",
              "trainer_sight_or_berry_tree_id", "script", "flag"}
    need(isinstance(obj, dict) and fields == obj.keys()
         and obj["trainer_type"] == "TRAINER_TYPE_NONE"
         and obj["flag"] == "0" and type(obj["elevation"]) is int and obj["elevation"] == 3
         and all(type(obj[key]) is int and obj[key] == 0
                 for key in ("movement_range_x", "movement_range_y"))
         and type(obj["trainer_sight_or_berry_tree_id"]) in (int, str)
         and obj["trainer_sight_or_berry_tree_id"] in (0, "0")
         and isinstance(obj["movement_type"], str) and obj["movement_type"] in FACING
         and isinstance(obj["graphics_id"], str)
         and re.fullmatch(r"OBJ_EVENT_GFX_[A-Z0-9_]+", obj["graphics_id"]),
         "use one stationary non-trainer NPC with elevation 3, no movement range and no flag")
    x, y = obj["x"], obj["y"]
    def open_tile(x, y):
        offset = 2 * (y * width + x)
        return (int.from_bytes(grid[offset:offset+2], "little") & 0xfc00) == 0x3000
    need(type(x) is int and type(y) is int and 0 < x < width-1 and 0 < y < height-1
         and open_tile(x, y) and any(open_tile(x+dx, y+dy)
                                     for dx, dy in ((1,0),(-1,0),(0,1),(0,-1))),
         "NPC needs an open elevation-3 tile with an accessible adjacent tile")
    label, body = name + "_EventScript_Guide", name + "_Text_Guide"
    need(obj["script"] == label and lines[:-1] == [
        name + "_MapScripts::", ".byte 0", label + "::", "lock", "faceplayer",
        f"msgbox {body}, MSGBOX_DEFAULT", "release", "end", body + ":"]
        and DIALOGUE_TEXT.fullmatch(lines[-1]),
        "guide script must use the documented single dialogue template (one or two lines, 28 characters each)")
    return x, y


def read_plan(source, map_id, layout_slot, expected_address, *, quest=False, dialogue=False, registry=None):
    need(MAP.fullmatch(map_id) and map_id != "MAP_DYNAMIC", "invalid authored map ID")
    entries, by_layout, reverse_warps, connections, layout_use, paths = (
        read_registry(source) if registry is None else registry)
    need(map_id in entries, "external room is not registered")
    group, number, row = entries[map_id]
    need((group, number) == expected_address, "map number changed; saved links may break")
    need(0 <= group < 128 and 0 <= number < 128, "map address exceeds Emerald’s signed warp range")
    for k in ("shared_events_map", "shared_scripts_map", "coord_events", "bg_events", "connections"):
        need(not row.get(k), f"unsupported external room field: {k}")
    selected = by_layout[row["layout"]]
    need(len(selected) == 1 and selected[0][0] == layout_slot and 0 < layout_slot <= 65535, "external layout changed slots")
    need(layout_use[row["layout"]] == 1, "external layout is shared")
    l = selected[0][1]
    w,h = l["width"],l["height"]
    need(l["layout_version"] == "emerald" and type(w) is int and type(h) is int and w > 0 and h > 0 and
         (w+15)*(h+14) <= 10240 and w*h*2 <= PAGE, "unsupported external grid size or layout type")
    path = safe_source_path(source, l["blockdata_filepath"])
    need(paths[path] == 1, "external block path is shared")
    data = path.read_bytes()
    need(len(data) == w*h*2 and any(data), "external grid must be exact nonzero Emerald block words")
    room_dir = f'data/maps/{row["name"]}'
    map_rel, script_rel = f"{room_dir}/map.json", f"{room_dir}/scripts.inc"
    script = safe_source_path(source, script_rel).read_text()
    script_lines = [line.strip() for line in script.splitlines() if line.strip()]
    objects = row.get("object_events") or []
    empty_script = [f'{row["name"]}_MapScripts::', '.byte 0']
    npc_position = None
    if quest:
        need(map_id == "MAP_XGBA_CEDAR_ROOM", "quest support is Cedar Room only")
        need(len(objects) == 1 and script_lines[:2] == empty_script,
             "expected one native guide and no map-entry scripts")
        obj, = objects
        need(obj["trainer_type"] == "TRAINER_TYPE_NONE" and obj["flag"] == "0"
             and obj["elevation"] == 3 and obj["movement_range_x"] == obj["movement_range_y"] == 0
             and obj["movement_type"] in {"MOVEMENT_TYPE_FACE_DOWN", "MOVEMENT_TYPE_FACE_UP",
                                           "MOVEMENT_TYPE_FACE_LEFT", "MOVEMENT_TYPE_FACE_RIGHT"}
             and re.fullmatch("OBJ_EVENT_GFX_[A-Z0-9_]+", obj["graphics_id"]),
             "unsupported Cedar guide object fields")
        x, y = obj["x"], obj["y"]
        need(type(x) is int and type(y) is int and 0 < x < w-1 and 2 <= y < h-1
             and (int.from_bytes(data[2*(y*w+x):2*(y*w+x)+2], "little") & 0xfc00) == 0x3000,
             "guide must stand on an open elevation-3 tile")
        symbol = obj["script"]
        need(NAME.fullmatch(symbol) and script_lines.count(f"{symbol}::") == 1,
             "guide event requires exactly one global attached script label")
    elif dialogue and (objects or script_lines != empty_script):
        need(isinstance(objects, list) and len(objects) == 1,
             "this room supports one stationary dialogue NPC and no map-entry scripts")
        npc_position = validate_room_dialogue(row["name"], objects[0], script_lines, w, h, data)
        includes = safe_source_path(source, "data/event_scripts.s").read_text().splitlines()
        need(sum(line.strip() == f'.include "{script_rel}"' for line in includes) == 1,
             "register the guide once in data/event_scripts.s")
    else:
        need(not objects and script_lines == empty_script, "only an empty native event and script table is accepted")
    authored_files = tuple((name, safe_source_path(source, name).read_bytes())
                           for name in (map_rel, script_rel)) if quest or npc_position else ()
    out = row.get("warp_events") or []
    need(1 <= len(out) <= 127, "expected one or more return warps")
    expected, seen = {}, set()
    for n, warp in enumerate(out):
        x,y,z = (warp[k] for k in ("x","y","elevation"))
        need(all(type(v) is int for v in (x,y,z)) and 0 <= x < w and 0 <= y < h and 0 <= z <= 15
             and (x,y) not in seen and (x,y) != npc_position, "invalid authored warp position")
        seen.add((x,y))
        dest,i = warp["dest_map"],index(warp["dest_warp_id"])
        need(dest != map_id and dest in entries and (dest,i) not in expected, "unknown or duplicate return warp")
        to_group,to_number,_ = entries[dest]
        need(0 <= to_group < 128 and 0 <= to_number < 128, "return map address exceeds Emerald’s signed warp range")
        expected[dest,i] = n
    need(not (connections[map_id] - {map_id}), "unsupported seamless connection")
    inbound = {(ident,i):index(dest) for ident,i,dest in reverse_warps[map_id] if ident != map_id}
    need(inbound == expected, "inbound and outbound warp links must be reciprocal")
    return Plan(map_id,group,number,layout_slot,w,h,path,data,tuple(sorted(inbound)),authored_files)


def changed_paths(source):
    def git_paths(*args):
        result = subprocess.check_output(["git", "-C", str(source), *args])
        return set(os.fsdecode(raw) for raw in result.split(b"\0") if raw)
    return (git_paths("diff", "--no-renames", "--name-only", "-z", "HEAD", "--")
            | git_paths("ls-files", "--others", "--exclude-standard", "-z"))


def rom_input_digest(author):
    h=hashlib.sha256()
    for name in sorted(changed_paths(author)-{GIFT_PATH,"porymap.project.cfg","porymap.user.cfg"}):
        dst=author/name
        need(dst.is_file() and not dst.is_symlink(), "missing or linked ROM input: "+name)
        rel=os.fsencode(name)
        raw=safe_source_path(author,name).read_bytes()
        h.update(len(rel).to_bytes(4,"big")+rel+hashlib.sha256(raw).digest())
    return h.hexdigest()


@contextmanager
def stage_editor_grid(editor, build, map_id, layout_slot, map_slot, *, quest=False, external_gift=False):
    # This checkpoint accepts grid-only edits to a room seeded in both trees.
    # Do not silently discard changes to event scripts, flags, tilesets or metadata.
    need(editor != build and editor not in build.parents and build not in editor.parents,
         "editor and build checkouts must be separate")
    authored = read_plan(editor, map_id, layout_slot, map_slot, quest=quest)
    staged = read_plan(build, map_id, layout_slot, map_slot)
    relative = authored.path.relative_to(editor).as_posix()
    need(relative == staged.path.relative_to(build).as_posix(), "build grid path differs")
    skip = {relative, "porymap.project.cfg", "porymap.user.cfg", *(name for name, _ in authored.authored_files)}
    if external_gift:
        skip.add(GIFT_PATH)
    for name in sorted((changed_paths(editor) | changed_paths(build)) - skip):
        pa, pb = editor / name, build / name
        need(pa.is_file() and pb.is_file() and not pa.is_symlink() and not pb.is_symlink(),
             f"grid-only build cannot mirror changed file: {name}")
        try:
            same = (read(editor, name) == read(build, name)) if name.endswith(".json") else (
                safe_source_path(editor, name).read_bytes() == safe_source_path(build, name).read_bytes())
        except (OSError, ValueError, UnicodeError) as exc:
            raise ValueError(f"cannot compare editor and build file: {name}") from exc
        need(same, f"grid-only build would discard changes in {name}")
    need(authored.width == staged.width and authored.height == staged.height
         and authored.ingress == staged.ingress, "editor and build room definitions differ")
    need(authored.path.read_bytes() == authored.grid and staged.path.read_bytes() == staged.grid,
         "map changed during sync")
    originals = [(safe_source_path(build, name), safe_source_path(build, name).read_bytes())
                 for name, _ in authored.authored_files]
    need(all(safe_source_path(editor, name).read_bytes() == content for name, content in authored.authored_files),
         "event source changed during sync")
    try:
        for (path, _), (_, content) in zip(originals, authored.authored_files, strict=True):
            path.write_bytes(content)
        staged.path.write_bytes(authored.grid)
        yield replace(staged, grid=authored.grid, authored_files=authored.authored_files)
    finally:
        for path, content in originals:
            path.write_bytes(content)
        staged.path.write_bytes(staged.grid)


@contextmanager
def stage_grid(plan):
    need(plan.path.read_bytes() == plan.grid, "map changed after validation")
    try:
        plan.path.write_bytes(bytes(len(plan.grid)))
        yield
    finally:
        plan.path.write_bytes(plan.grid)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def emit(plan, rom, out, gift=None, inputs=None):
    cart = rom.read_bytes()
    need(0 < len(cart) <= WINDOW and plan.grid not in cart, "invalid cartridge size or external grid still embedded")
    need(not out.exists() and not out.is_symlink(), "choose a new output directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".xgba-porymap-", dir=out.parent) as tmp:
        bundle = Path(tmp) / "bundle"
        bundle.mkdir()
        (bundle / "creator.gba").write_bytes(cart)
        side = bundle / "creator-grid.bin"
        with side.open("xb") as f:
            f.seek(START)
            f.write(plan.grid)
            if gift is not None:
                f.write(gift)
        (bundle / "creator-grid.json").write_text(json.dumps({
            "format":"xgba-resource-manifest","version":1,"data_file":side.name,
            "source_identity":{"id":"rhh-emerald-expansion-1.17.2","sha256":sha(cart)},
            "resources":[{"id":f"rhh.m.{plan.layout:04x}.00","offset":START,"length":len(plan.grid),"sha256":sha(plan.grid)}]
                        + ([{"id":GIFT_ID,"offset":START+len(plan.grid),"length":len(gift),"sha256":sha(gift)}] if gift is not None else []),
            **({"xgba_cedar_sidecar_gift":1,"rom_inputs_sha256":inputs} if gift is not None else {}),
        },sort_keys=True,indent=2)+"\n")
        need(not out.exists() and not out.is_symlink(), "output appeared during build")
        bundle.rename(out)
    return {"map":plan.map_id,"layout":plan.layout,"map_address":[plan.group,plan.number],
            "ingress":plan.ingress,"authored_bytes":len(plan.grid),"logical_offset":START,
            "grid_sha256":sha(plan.grid),"rom_sha256":sha(cart),"base_bytes":len(cart),"runtime_verified":False,"native_event_rom":bool(plan.authored_files)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True,help="disposable writable Porymap source checkout")
    p.add_argument("--editor-source",type=Path,help="optional separate Porymap checkout; grid-only sync")
    p.add_argument("--map",required=True)
    p.add_argument("--layout-slot",type=int,required=True)
    p.add_argument("--map-slot",type=int,nargs=2,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--jobs",type=int,default=4)
    p.add_argument("--native-quest", action="store_true", help="accept one stock NPC and native room script from the authoring checkout")
    p.add_argument("--external-gift", action="store_true", help="source Cedar guide data from the required sidecar recipe page")
    p.add_argument("--repack-from", type=Path, help="reuse a verified work bundle cartridge with the same linked Cedar grid")
    p.add_argument("--plan-only",action="store_true")
    a=p.parse_args()
    root=a.source.resolve()
    editor=a.editor_source.resolve() if a.editor_source else None
    need(not a.external_gift or a.native_quest, "external gift requires the native quest scaffold")
    need(not a.repack_from or a.external_gift, "repack is restricted to the external gift schema")
    plan=read_plan(editor or root,a.map,a.layout_slot,tuple(a.map_slot),quest=a.native_quest)
    gift=gift_bytes(read(editor or root,GIFT_PATH)) if a.external_gift else None
    inputs=rom_input_digest(editor or root) if a.external_gift else None
    if a.plan_only:
        print(f"{plan.map_id}: {plan.width}×{plan.height}, {len(plan.grid)} bytes, ingress {plan.ingress}")
        return
    need(not a.output.exists(), "choose a new output directory")
    if a.repack_from:
        prior=a.repack_from.resolve()
        metadata=read(prior,"creator-grid.json")
        rom=safe_source_path(prior,"creator.gba")
        need(metadata.get("xgba_cedar_sidecar_gift")==1 and sha(rom.read_bytes())==metadata["source_identity"]["sha256"],
             "prior ROM was not built for the same external gift ABI")
        need(metadata["resources"][0]["sha256"]==sha(plan.grid) and metadata["rom_inputs_sha256"]==inputs,
             "ROM inputs changed; repack only accepts gift recipe edits")
        print(json.dumps(emit(plan,rom,a.output,gift,inputs),indent=2))
        return
    sync = stage_editor_grid(editor,root,a.map,a.layout_slot,tuple(a.map_slot),quest=a.native_quest,
                             external_gift=a.external_gift) if editor else nullcontext(plan)
    with sync as staged, patched_source(root,"emerald"), stage_ingress(root,plan.map_id,external_gift=a.external_gift), stage_grid(staged):
        subprocess.run(["make","emerald",f"-j{a.jobs}"],cwd=root,check=True)
    print(json.dumps(emit(plan,root/"pokeemerald.gba",a.output,gift,inputs),indent=2))


if __name__ == "__main__":
    main()
