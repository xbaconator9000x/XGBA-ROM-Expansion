"""Add original Porymap-format layouts to exercise actual cartridge capacity."""
import argparse
import json
from pathlib import Path
import shutil

from xgba_porymap_fixture import change as cedar
from xgba_porymap_dense_pack import gallery,WIDTH,HEIGHT


def add_native_guide(project):
    """Provide an ordinary one-time Emerald item script and editable object."""
    room = project / "data/maps/XgbaCedarRoom"
    map_path = room / "map.json"
    script_path = room / "scripts.inc"
    row = json.loads(map_path.read_text())
    if row["object_events"]:
        raise ValueError("Cedar already has an object; refusing to overwrite it")
    row["object_events"] = [dict(
        graphics_id="OBJ_EVENT_GFX_SCIENTIST_1", x=6, y=4, elevation=3,
        movement_type="MOVEMENT_TYPE_FACE_DOWN", movement_range_x=0,
        movement_range_y=0, trainer_type="TRAINER_TYPE_NONE",
        trainer_sight_or_berry_tree_id="0", script="XgbaCedarRoom_Guide", flag="0")]
    script = script_path.read_text()
    if script.strip().split() != ["XgbaCedarRoom_MapScripts::", ".byte", "0"]:
        raise ValueError("Cedar has existing scripts; refusing to overwrite them")
    script_path.write_text(script + """
XgbaCedarRoom_Guide::
    lock
    faceplayer
    goto_if_set FLAG_UNUSED_0x91F, XgbaCedarRoom_GuideClaimed
    giveitem ITEM_NEST_BALL, 1
    goto_if_eq VAR_RESULT, FALSE, XgbaCedarRoom_GuideDone
    setflag FLAG_UNUSED_0x91F
    goto XgbaCedarRoom_GuideDone

XgbaCedarRoom_GuideClaimed::
    msgbox XgbaCedarRoom_ClaimedText, MSGBOX_DEFAULT
XgbaCedarRoom_GuideDone::
    release
    end

XgbaCedarRoom_ClaimedText:
    .string "You already have your gift.$"
""")
    map_path.write_text(json.dumps(row, indent=2) + "\n")


def generate(project,count,*,native_guide=False):
    cedar(project)
    if native_guide:
        add_native_guide(project)
    lp=project/"data/layouts/layouts.json"
    root=json.loads(lp.read_text())
    prototype=root["layouts"][-1]
    for index in range(count):
        name=f"XgbaGallery{index:04d}"
        stem=Path("data/layouts")/name
        (project/stem).mkdir()
        row=dict(prototype,id=f"LAYOUT_XGBA_GALLERY_{index:04d}",name=name+"_Layout",
                 width=WIDTH,height=HEIGHT,border_filepath=(stem/"border.bin").as_posix(),
                 blockdata_filepath=(stem/"map.bin").as_posix())
        shutil.copyfile(project/prototype["border_filepath"],project/row["border_filepath"])
        (project/row["blockdata_filepath"]).write_bytes(gallery(index))
        root["layouts"].append(row)
    lp.write_text(json.dumps(root,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    p.add_argument("--galleries",type=int,default=510)
    p.add_argument("--native-guide",action="store_true",help="include an editable Cedar guide with a one-time item")
    a=p.parse_args()
    if not 0<=a.galleries<=600: p.error("bounded fixture: 0–600 gallery layouts")
    generate(a.project,a.galleries,native_guide=a.native_guide)
