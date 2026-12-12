"""Opt-in, authenticated native entry slices; a page represents a landing, not a full game."""
from contextlib import contextmanager
import json
from pathlib import Path
import struct
from xgba_expansion_source_adapter import _one

ROOMS={
    "monoroom":("XgbaMonomythRoom","MAP_XGBA_MONOMYTH_ROOM","LAYOUT_XGBA_MONOMYTH_ROOM",10,8,6),
    "monolower":("XgbaMonomythLower","MAP_XGBA_MONOMYTH_LOWER","LAYOUT_XGBA_MONOMYTH_LOWER",12,11,7),
    "shadowbase":("XgbaUnboundShadowBase","MAP_XGBA_UNBOUND_SHADOW_BASE","LAYOUT_XGBA_UNBOUND_SHADOW_BASE",33,25,8),
    "monooutside":("XgbaMonomythOutside","MAP_XGBA_MONOMYTH_OUTSIDE","LAYOUT_XGBA_MONOMYTH_OUTSIDE",54,55,9),
}
CLOCK=r"""
XgbaMonomythClock::
    lockall
    goto_if_set FLAG_UNUSED_0x27B, XgbaMonomythAlready
    fadescreen FADE_TO_BLACK
    callnative XgbaMonomythClockBegin
    waitstate
    setflag FLAG_UNUSED_0x27B
    callnative XgbaMonomythClockObserved
    releaseall
    end
XgbaMonomythAlready::
    releaseall
    end
XgbaMonomythGuard::
    goto_if_set FLAG_UNUSED_0x27B, XgbaMonomythGuardDone
    lockall
    callnative XgbaMonomythBlocked
    applymovement OBJ_EVENT_ID_PLAYER, XgbaMonomythStepBack
    waitmovement 0
    msgbox XgbaMonomythGuardText, MSGBOX_DEFAULT
    releaseall
XgbaMonomythGuardDone::
    end
XgbaMonomythStepBack:
    walk_down
    step_end
XgbaMonomythGuardText:
    .string "Set the clock before you leave.$"
XgbaMonomythStairDown::
    goto_if_unset FLAG_UNUSED_0x27B, XgbaMonomythGuardDone
    lockall
    callnative XgbaMonomythQueueLower
    goto_if_eq VAR_RESULT, FALSE, XgbaMonomythStairRefuse
    warp MAP_XGBA_MONOMYTH_LOWER, 7, 2
    waitstate
XgbaMonomythStairRefuse::
    releaseall
    end
"""

def scripts(role):
    if role=="monoroom":
        return CLOCK,[],[
            dict(type="trigger",x=x,y=y,elevation=0,var="VAR_TEMP_0",var_value="0",script=label)
            for x,y,label in [(8,3,"XgbaMonomythGuard"),(9,3,"XgbaMonomythGuard"),(8,2,"XgbaMonomythStairDown")]],[
            dict(type="sign",x=5,y=1,elevation=0,player_facing_dir="BG_EVENT_PLAYER_FACING_ANY",script="XgbaMonomythClock")]
    if role=="monolower":
        return r"""
XgbaMonomythExitHome::
    lockall
    callnative XgbaMonomythQueueOutside
    goto_if_eq VAR_RESULT, FALSE, XgbaMonomythExitRefuse
    warp MAP_XGBA_MONOMYTH_OUTSIDE, 40, 22
    waitstate
XgbaMonomythExitRefuse::
    releaseall
    end
""",[],[dict(type="trigger",x=x,y=9,elevation=0,var="VAR_TEMP_0",var_value="0",
             script="XgbaMonomythExitHome") for x in (5,6)],[]
    if role=="shadowbase":
        # This is intentionally not at the donor's guarded story exit (21,23).
        return r"""
XgbaShadowBaseTestReturn::
    lockall
    msgbox XgbaShadowBaseTestReturnPrompt, MSGBOX_YESNO
    goto_if_eq VAR_RESULT, NO, XgbaShadowBaseStay
    warp MAP_LITTLEROOT_TOWN, 10, 4
    waitstate
XgbaShadowBaseStay::
    releaseall
    end
XgbaShadowBaseTestReturnPrompt:
    .string "XGBA TEST RETURN\n"
    .string "Return to Littleroot Town?$"
""",[dict(graphics_id="OBJ_EVENT_GFX_SIGN",x=2,y=4,elevation=3,
    movement_type="MOVEMENT_TYPE_FACE_LEFT",movement_range_x=0,movement_range_y=0,
    trainer_type="TRAINER_TYPE_NONE",trainer_sight_or_berry_tree_id="0",
    script="XgbaShadowBaseTestReturn",flag="0")],[],[]
    return "",[],[],[]

@contextmanager
def shells(src,monomyth,unbound):
    if not (monomyth or unbound):
        yield {}
        return
    group_path,layout_path,event_path=(src/p for p in ("data/maps/map_groups.json","data/layouts/layouts.json","data/event_scripts.s"))
    backups={p:p.read_bytes() for p in (group_path,layout_path,event_path)}
    groups,layouts=map(json.loads,(backups[group_path],backups[layout_path]))
    source_event=backups[event_path].decode()
    group=groups["group_order"][0]
    room_template=json.loads((src/"data/maps/XgbaNewBark/map.json").read_text())
    layout_template=dict(layouts["layouts"][-1])
    roles=(["monoroom","monolower","monooutside"] if monomyth else [])+(["shadowbase"] if unbound else [])
    added,ident=[],{}
    try:
        for role in roles:
            name,mid,lid,w,h,_=ROOMS[role]
            ident[role]=(len(layouts["layouts"])+1,len(groups[group]))
            groups[group].append(name)
            layouts["layouts"].append(dict(layout_template,id=lid,name=name+"_Layout",
                 width=w,height=h,blockdata_filepath=f"data/layouts/{name}/map.bin"))
            files=[src/"data"/kind/name for kind in ("layouts","maps")]
            for directory in files:
                directory.mkdir(); added.append(directory)
            extra,npcs,coords,bg=scripts(role)
            room=dict(room_template,id=mid,name=name,layout=lid,map_type="MAP_TYPE_TOWN" if role=="monooutside" else "MAP_TYPE_INDOOR",
                show_map_name=False,connections=None,warp_events=[],bg_events=bg,coord_events=coords,object_events=npcs)
            (files[0]/"map.bin").write_bytes(struct.pack("<H",0x3401)*w*h)
            (files[1]/"map.json").write_text(json.dumps(room,indent=2)+"\n")
            (files[1]/"scripts.inc").write_text(f"{name}_MapScripts::\n    .byte 0\n"+extra)
            source_event+=f'\n\t.include "data/maps/{name}/scripts.inc"\n'
        group_path.write_text(json.dumps(groups,indent=2)+"\n")
        layout_path.write_text(json.dumps(layouts,indent=2)+"\n")
        event_path.write_text(source_event)
        yield ident
    finally:
        for p,b in backups.items(): p.write_bytes(b)
        for folder in reversed(added):
            for f in ("map.json","scripts.inc","map.bin","header.inc","events.inc","connections.inc"):
                (folder/f).unlink(missing_ok=True)
            folder.rmdir()

def runtime(s,monomyth,unbound,warehouse=False):
    desc=[]
    base='     "hns.newbark.primary.00","hns.newbark.secondary.00",1170u,512u},'
    if warehouse:
        base='     "tre.warehouse.primary.00","tre.warehouse.secondary.00",504u,91u},'
    else:
        desc.append('    {0}, /* Warehouse remains reserved when not built. */')
    joins=[]
    for role,(name,mid,lid,w,h,world) in ROOMS.items():
        use=unbound if role=="shadowbase" else monomyth
        if use:
            rid=f"new.{role}"
            desc.append(f'    {{"{rid}.grid.00","{rid}.border.00","{rid}.layers.00","{rid}.palette.00",\n'
                        f'      "{rid}.primary.00","{rid}.secondary.00",{w*h}u,512u}},')
            joins.append(f'    if (group==MAP_GROUP({mid}) && number==MAP_NUM({mid})) return {world}u;')
        else:
            desc.append("    {0}, /* Unselected donor room. */")
    s=_one(s,base,base+"\n"+"\n".join(desc),"Assign stable native loader slots to verified donors")
    at="void XgbaThreeWorldBindDestination(u8 group,u8 number)\n{"
    fn='''static u8 XgbaNewCampaignSavedRoom(u8 group,u8 number)
{
'''+ "\n".join(joins)+'''
    return 0u;
}

'''
    fn += '''void XgbaThreeWorldBeginColdLoad(s8 group,s8 number)
{
    if (group>=0 && number>=0 && XgbaNewCampaignSavedRoom(group,number))
    {
        sWorldLoad.failed=FALSE;
        sWorldLoad.mode=XGBA_LOAD_COLD;
    }
}

'''
    s=_one(s,at,fn+at,"Resolve only known donor shells during native cold Continue")
    at='    else if (sWorldGroup!=group || sWorldMap!=number)\n        sWorld=0u;'
    s=_one(s,at,'''    else if (sWorldGroup!=group || sWorldMap!=number || !sWorld)
    {
        world=XgbaNewCampaignSavedRoom(group,number);
        sWorld=0u;
        if (world && !XgbaThreeWorldActivate(world,group,number))
            XgbaThreeWorldNoteLoadFailure();
    }''',"Re-authenticate the imported area when stock Continue restores its saved layout")
    return s

def clock_patch(s):
    needle="static void XgbaRocketObserveField(void)\n{"
    code='''#include "main.h"
#include "wallclock.h"

EWRAM_DATA volatile u32 gXgbaMonomythWitness[4] = {0};
static EWRAM_DATA struct Time sXgbaMonoPreviousClock = {0};

static void XgbaMonomythClockReturn(void)
{
    /* The native analog UI changes a save-local offset, not host time.
     * Keep the campaign's confirmation flag without replacing Emerald's offset. */
    gSaveBlock2Ptr->localTimeOffset=sXgbaMonoPreviousClock;
    SetMainCallback2(CB2_ReturnToFieldContinueScriptPlayMapMusic);
}

void XgbaMonomythClockBegin(struct ScriptContext *ctx)
{
    (void)ctx;
    sXgbaMonoPreviousClock=gSaveBlock2Ptr->localTimeOffset;
    gMain.savedCallback=XgbaMonomythClockReturn;
    SetMainCallback2(CB2_StartWallClock);
    ++gXgbaMonomythWitness[0];
}

void XgbaMonomythClockObserved(struct ScriptContext *ctx)
{
    (void)ctx;
    ++gXgbaMonomythWitness[1];
}

void XgbaMonomythBlocked(struct ScriptContext *ctx)
{
    (void)ctx;
    ++gXgbaMonomythWitness[2];
}

void XgbaMonomythQueueLower(struct ScriptContext *ctx)
{
    extern bool8 XgbaThreeWorldQueue(u8 world,u8 group,u8 number);
    (void)ctx;
    gSpecialVar_Result=FlagGet(FLAG_UNUSED_0x27B)
        && XgbaThreeWorldQueue(7,MAP_GROUP(MAP_XGBA_MONOMYTH_LOWER),MAP_NUM(MAP_XGBA_MONOMYTH_LOWER));
}

void XgbaMonomythQueueOutside(struct ScriptContext *ctx)
{
    extern bool8 XgbaThreeWorldQueue(u8 world,u8 group,u8 number);
    (void)ctx;
    gSpecialVar_Result=FlagGet(FLAG_UNUSED_0x27B)
        && XgbaThreeWorldQueue(9,MAP_GROUP(MAP_XGBA_MONOMYTH_OUTSIDE),MAP_NUM(MAP_XGBA_MONOMYTH_OUTSIDE));
}

'''
    return _one(s,needle,code+needle+"\n    gXgbaMonomythWitness[3]=FlagGet(FLAG_UNUSED_0x27B);","Isolate the Monomyth clock state from other campaign scripts")


def save_menu(s, monomyth, unbound):
    """Name the exact imported map without impersonating a stock healing location."""
    extra = []
    if monomyth:
        for role in ("monooutside", "monoroom", "monolower"):
            extra.append((ROOMS[role][1], "CHAMOMILE TOWN"))
    if unbound:
        extra.append((ROOMS["shadowbase"][1], "SHADOW BASE"))
    for map_id, name in extra:
        s = _one(
            s,
            "        GetMapNameGeneric(string, gMapHeader.regionMapSectionId);",
            f"""        if (gSaveBlock1Ptr->location.mapGroup == MAP_GROUP({map_id})
         && gSaveBlock1Ptr->location.mapNum == MAP_NUM({map_id}))
        {{
            static const u8 sLocation[] = _("{name}");
            StringCopy(string, sLocation);
            break;
        }}
        GetMapNameGeneric(string, gMapHeader.regionMapSectionId);""",
            "Use exact imported map to identify Save location",
        )
    return s
