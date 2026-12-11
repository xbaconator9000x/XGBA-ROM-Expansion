"""Reversible native shells for the verified H&S connected-room crossings."""
from contextlib import contextmanager
import json
import struct

ROOMS = {
    "gate": ("XgbaRoute35Gate", "MAP_XGBA_ROUTE35_GATE", "LAYOUT_XGBA_ROUTE35_GATE", 15, 12),
    "route": ("XgbaRoute35", "MAP_XGBA_ROUTE35", "LAYOUT_XGBA_ROUTE35", 40, 49),
}
CROSSINGS = {
    "gold": [(33, 7, "EnterGateSouth"), (34, 7, "EnterGateSouth")],
    "gate": [(7, 1, "EnterRoute35"), (7, 9, "ReturnGoldenrod")],
    "route": [(13, 48, "EnterGateNorth"), (14, 48, "EnterGateNorth")],
}
DESTINATIONS = {
    # Arrive one native walking tile beyond the reciprocal trigger, so the
    # trigger only fires on a new physical step rather than ping-ponging.
    "EnterGateSouth": (3, ROOMS["gate"][1], 7, 8),
    "EnterRoute35": (4, ROOMS["route"][1], 13, 47),
    "EnterGateNorth": (3, ROOMS["gate"][1], 7, 2),
    "ReturnGoldenrod": (2, "MAP_XGBA_GOLDENROD", 33, 8),
}


def coordinate_events(room):
    return [dict(type="trigger",x=x,y=y,elevation=3,var="VAR_TEMP_0",
                 var_value="0",script=f"XgbaRoute35_{script}")
            for x,y,script in CROSSINGS[room]]


def scripts():
    lines=[]
    for name,(world,map_id,x,y) in DESTINATIONS.items():
        lines.append(f"""XgbaRoute35_{name}::
    lockall
    setvar VAR_0x8000, {world}
    callnative XgbaThreeWorldQueueCrossing
    goto_if_eq VAR_RESULT, FALSE, XgbaRoute35_Refuse
    warp {map_id}, {x}, {y}
    waitstate
    releaseall
    end
""")
    return "".join(lines)+"""XgbaRoute35_Refuse::
    releaseall
    end
"""


@contextmanager
def shells(src, camp, enabled, bryan=False, kim=False, mixed=False):
    if not enabled:
        yield {}
        return
    group_path=src/"data/maps/map_groups.json"
    layouts_path=src/"data/layouts/layouts.json"
    events_path=src/"data/event_scripts.s"
    gold_map=src/"data/maps/XgbaGoldenrod/map.json"
    files=(group_path,layouts_path,events_path,gold_map)
    originals={p:p.read_bytes() for p in files}
    groups,layouts,gold=(json.loads(originals[p]) for p in (group_path,layouts_path,gold_map))
    group=groups["group_order"][camp.map_group]
    shell_template=dict(layouts["layouts"][-1])
    original_gold=dict(gold)
    gold["coord_events"]=coordinate_events("gold")
    created=[]
    identity={}
    events=originals[events_path].decode()
    try:
        for room,(name,map_id,layout_id,w,h) in ROOMS.items():
            layout_number=len(layouts["layouts"])+1
            map_number=len(groups[group])
            identity[room]=(layout_number,map_number)
            groups[group].append(name)
            layouts["layouts"].append(dict(shell_template,id=layout_id,name=name+"_Layout",
                width=w,height=h,blockdata_filepath=f"data/layouts/{name}/map.bin"))
            dmap,dlay=src/"data/maps"/name,src/"data/layouts"/name
            for d in (dmap,dlay):
                d.mkdir(); created.append(d)
            row=dict(original_gold,id=map_id,name=name,layout=layout_id,
                     map_type="MAP_TYPE_INDOOR" if room=="gate" else "MAP_TYPE_ROUTE",
                     object_events=[],warp_events=[],coord_events=coordinate_events(room))
            if room=="route" and bryan:
                row["object_events"]=[dict(original_gold["object_events"][0],
                    x=18,y=41,graphics_id="OBJ_EVENT_GFX_XGBA_SAJADI",
                    movement_type="MOVEMENT_TYPE_FACE_DOWN",script="XgbaImportedTrainerTalk")]
            if room=="route" and kim:
                row["object_events"].append(dict(row["object_events"][0],
                    x=10,y=38,graphics_id="OBJ_EVENT_GFX_PICNICKER" if mixed else "OBJ_EVENT_GFX_XGBA_KIM"))
            (dmap/"map.json").write_text(json.dumps(row,indent=2)+"\n")
            (dmap/"scripts.inc").write_text(f"{name}_MapScripts::\n    .byte 0\n"+
                (scripts() if room=="gate" else ""))
            (dlay/"map.bin").write_bytes(struct.pack("<H",0x3401)*(w*h))
            events+=f'\n\t.include "data/maps/{name}/scripts.inc"\n'
        (gold_map).write_text(json.dumps(gold,indent=2)+"\n")
        group_path.write_text(json.dumps(groups,indent=2)+"\n")
        layouts_path.write_text(json.dumps(layouts,indent=2)+"\n")
        events_path.write_text(events)
        yield identity
    finally:
        for path,b in originals.items(): path.write_bytes(b)
        for d in reversed(created):
            for name in ("map.json","scripts.inc","map.bin","header.inc","events.inc","connections.inc"):
                (d/name).unlink(missing_ok=True)
            d.rmdir()
