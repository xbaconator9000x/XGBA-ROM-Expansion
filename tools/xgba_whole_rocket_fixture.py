"""Privately stage a real native item object for the opt-in full Rocket transport test."""
import json


def patch_room(original):
    d=json.loads(original)
    if any((o["x"],o["y"])==(11,4) for o in d["object_events"]):
        raise ValueError("Native pickup tile must be free")
    d["object_events"].append(dict(graphics_id="OBJ_EVENT_GFX_ITEM_BALL",
        x=11,y=4,elevation=3,movement_type="MOVEMENT_TYPE_FACE_DOWN",
        movement_range_x=0,movement_range_y=0,trainer_type="TRAINER_TYPE_NONE",
        trainer_sight_or_berry_tree_id="0",script="XgbaWholeRocketPickUp",flag="FLAG_UNUSED_0x27C"))
    return json.dumps(d,indent=2)+"\n"


def patch_script(original):
    return original+"""
XgbaWholeRocketPickUp::
    lock
    giveitem ITEM_POTION
    goto_if_eq VAR_RESULT, FALSE, XgbaWholeRocketPickUpEnd
    setflag FLAG_UNUSED_0x27C
    removeobject VAR_LAST_TALKED
XgbaWholeRocketPickUpEnd::
    release
    end
"""
