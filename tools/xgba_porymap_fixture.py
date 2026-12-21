"""Author a small original room with stock metatiles in a disposable Emerald checkout."""
import argparse
import json
from pathlib import Path
import shutil
import struct

MAP = "XgbaCedarRoom"
MAP_ID = "MAP_XGBA_CEDAR_ROOM"
LAYOUT = "LAYOUT_XGBA_CEDAR_ROOM"
LAB = "LittlerootTown_ProfessorBirchsLab"


def change(src):
    def load(p): return json.loads((src/p).read_text())
    def save(p, x): (src/p).write_text(json.dumps(x,indent=2)+"\n")
    gp = "data/maps/map_groups.json"
    groups = load(gp)
    group = next(key for key in groups["group_order"] if LAB in groups[key])
    address = groups["group_order"].index(group), len(groups[group])
    assert MAP not in groups[group]
    lp = "data/layouts/layouts.json"
    layouts = load(lp)
    layout = dict(next(x for x in layouts["layouts"] if x["name"] == f"{LAB}_Layout"))
    room_dir = src / f"data/maps/{MAP}"
    data_dir = src / f"data/layouts/{MAP}"
    room_dir.mkdir()
    data_dir.mkdir()
    border = layout["border_filepath"]
    layout.update(id=LAYOUT,name=f"{MAP}_Layout",width=13,height=13,
                  border_filepath=f"data/layouts/{MAP}/border.bin",
                  blockdata_filepath=f"data/layouts/{MAP}/map.bin")
    shutil.copyfile(src/border,src/layout["border_filepath"])
    # A new quiet exhibition room with paired display cabinets and central aisle.
    grid = [[0x3202]*13 for _ in range(13)]
    grid[0] = [0x0608]*13
    grid[1] = [0x060a]*13
    for y in range(2,12):
        grid[y][0] = grid[y][12] = 0x0632
    for x in (2,9):
        for y in (3,7):
            grid[y][x:x+2] = [0x062c,0x062d]
            grid[y+1][x:x+2] = [0x0634,0x0635]
            grid[y+2][x:x+2] = [0x323d,0x323e]
    grid[2][5:8] = [0x0614,0x0615,0x3216]
    grid[3][5:8] = [0x061c,0x061d,0x061e]
    grid[12] = [0x0632]*13
    grid[12][6] = 0x0206
    (src/layout["blockdata_filepath"]).write_bytes(struct.pack("<169H",*(v for line in grid for v in line)))
    groups[group].append(MAP)
    layouts["layouts"].append(layout)
    template = load(f"data/maps/{LAB}/map.json")
    template.update(id=MAP_ID,name=MAP,layout=LAYOUT,object_events=[],coord_events=[],bg_events=[],
                    warp_events=[dict(x=6,y=12,elevation=0,dest_map="MAP_LITTLEROOT_TOWN",dest_warp_id="2")])
    save(f"data/maps/{MAP}/map.json",template)
    (room_dir/"scripts.inc").write_text(f"{MAP}_MapScripts::\n\t.byte 0\n")
    ep = src/"data/event_scripts.s"
    old = f'\t.include "data/maps/{LAB}/scripts.inc"'
    data = ep.read_text()
    assert data.count(old)==1
    ep.write_text(data.replace(old,old+f'\n\t.include "data/maps/{MAP}/scripts.inc"'))
    ingress_p = "data/maps/LittlerootTown/map.json"
    ingress = load(ingress_p)
    door = ingress["warp_events"][2]
    assert (door["x"],door["y"],door["dest_map"]) == (7,16,"MAP_LITTLEROOT_TOWN_PROFESSOR_BIRCHS_LAB")
    door.update(dest_map=MAP_ID,dest_warp_id="0")
    save(ingress_p,ingress)
    save(lp,layouts)
    save(gp,groups)
    return len(layouts["layouts"]),*address


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    print(*change(p.parse_args().source))
