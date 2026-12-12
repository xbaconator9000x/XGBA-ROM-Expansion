"""Add the bounded Rocket Warehouse arrival and north guard to the test guest."""
from contextlib import contextmanager
from pathlib import Path
import json
import struct

from xgba_expansion_source_adapter import _one

NAME = "XgbaRocketWarehouse"
MAP = "MAP_XGBA_ROCKET_WAREHOUSE"
LAYOUT = "LAYOUT_XGBA_ROCKET_WAREHOUSE"


@contextmanager
def shell(src, actors_rom=None):
    group_path, layout_path, event_path = (src / p for p in
        ("data/maps/map_groups.json","data/layouts/layouts.json","data/event_scripts.s"))
    originals = {p: p.read_bytes() for p in (group_path,layout_path,event_path)}
    groups = json.loads(originals[group_path])
    layouts = json.loads(originals[layout_path])
    group = groups["group_order"][0]
    number = len(groups[group])
    groups[group].append(NAME)
    lid = len(layouts["layouts"]) + 1
    if lid != 790:
        raise ValueError("Unexpected Warehouse fixture layout slot")
    layouts["layouts"].append(dict(layouts["layouts"][-1],id=LAYOUT,name=NAME+"_Layout",
         width=24,height=21,blockdata_filepath=f"data/layouts/{NAME}/map.bin"))
    route=json.loads((src/"data/maps/XgbaNewBark/map.json").read_text())
    route.update(id=MAP,name=NAME,layout=LAYOUT,map_type="MAP_TYPE_INDOOR",
        show_map_name=False,connections=None,warp_events=[],bg_events=[],object_events=[],
        coord_events=[dict(type="trigger",x=2,y=5,elevation=0,var="VAR_TEMP_0",var_value="0",
                           script="XgbaRocketWarehouse_North")])
    if actors_rom:
        from xgba_tre_warehouse_actors import read
        route["object_events"]=read(actors_rom)[1]
    paths = []
    try:
        for sub in ("layouts","maps"):
            directory=src/"data"/sub/NAME
            directory.mkdir()
            paths.append(directory)
        (paths[0]/"map.bin").write_bytes(struct.pack("<H",0x3401)*24*21)
        (paths[1]/"map.json").write_text(json.dumps(route,indent=2)+"\n")
        (paths[1]/"scripts.inc").write_text(f"{NAME}_MapScripts::\n    .byte 0\n"+r"""
XgbaRocketWarehouse_North::
    lock
    applymovement OBJ_EVENT_ID_PLAYER, XgbaRocketWarehouse_StepBack
    waitmovement 0
    callnative XgbaRocketWarehouseNativeText
    release
    end

XgbaRocketWarehouse_ActorNoOp::
    end

XgbaRocketWarehouse_StepBack:
    walk_down
    step_end
""")
        event_path.write_bytes(originals[event_path]+f'\n\t.include "data/maps/{NAME}/scripts.inc"\n'.encode())
        group_path.write_text(json.dumps(groups,indent=2)+"\n")
        layout_path.write_text(json.dumps(layouts,indent=2)+"\n")
        yield lid,number
    finally:
        for p,b in originals.items(): p.write_bytes(b)
        for p in reversed(paths):
            for n in ("map.json","scripts.inc","map.bin","header.inc","events.inc","connections.inc"):
                (p/n).unlink(missing_ok=True)
            p.rmdir()


def overworld(s):
    at="    extern bool8 XgbaThreeWorldQueue(u8 world, u8 group, u8 number);"
    return _one(s,at,at+"""
    if (XgbaThreeWorldQueue(5, MAP_GROUP(MAP_XGBA_ROCKET_WAREHOUSE), MAP_NUM(MAP_XGBA_ROCKET_WAREHOUSE)))
        SetWarpDestination(MAP_GROUP(MAP_XGBA_ROCKET_WAREHOUSE),
                           MAP_NUM(MAP_XGBA_ROCKET_WAREHOUSE), WARP_ID_NONE, 2, 6);
    else""", "Pin the opt-in start to the verified Warehouse before Burned Tower fallback")


def runtime(s, actors=False):
    at='     "hns.newbark.primary.00","hns.newbark.secondary.00",1170u,512u},'
    s=_one(s,at,at+'''
    {"tre.warehouse.grid.00","tre.warehouse.border.00","tre.warehouse.layers.00","tre.warehouse.palette.00",
     "tre.warehouse.primary.00","tre.warehouse.secondary.00",504u,91u},''',"Warehouse authenticated map record")
    at="static bool8 XgbaThreeWorldActivate(u8 world,u8 group,u8 number)"
    s=_one(s,at,'''
EWRAM_DATA volatile u32 gXgbaRocketWarehouseWitness[2]={0};
static EWRAM_DATA u8 sWarehouseText[96]={0};
static EWRAM_DATA u8 sWarehouseCall[9]={0};

static bool8 XgbaWarehouseTextPage(bool8 preflight)
{
    u32 i,text;
    if (!TreRead("tre.warehouse.north_text.00",preflight?NULL:sWarehouseText,96u))
        return FALSE;
    if (preflight) return TRUE;
    for (i=0;i<96u && sWarehouseText[i]!=0xFFu;++i) {}
    if (i==0 || i==96u) return FALSE;
    text=(u32)sWarehouseText;
    sWarehouseCall[0]=15u; sWarehouseCall[1]=0u;
    for (i=0;i<4u;++i) sWarehouseCall[2+i]=(u8)(text>>(8u*i));
    sWarehouseCall[6]=9u; sWarehouseCall[7]=4u; sWarehouseCall[8]=3u;
    gXgbaRocketWarehouseWitness[0]=1;
    return TRUE;
}

void XgbaRocketWarehouseNativeText(struct ScriptContext *ctx)
{
    if (sWorld==5u && gSaveBlock1Ptr->location.mapGroup==sWorldGroup &&
            gSaveBlock1Ptr->location.mapNum==sWorldMap)
    {
        ++gXgbaRocketWarehouseWitness[1];
        ScriptCall(ctx,sWarehouseCall);
    }
}
'''+at,"Emit one source-text call through the native bounded field interpreter")
    if actors:
        s=_one(s,at,"extern u8 gXgbaWarehouseActorPage[5536];\n"+at,"Warehouse actor sidecar")
    s=_one(s,"    sWorldGroup=group;\n    sWorldMap=number;",
           "    if (world==5u && !XgbaWarehouseTextPage(FALSE)) return FALSE;\n    sWorldGroup=group;\n    sWorldMap=number;",
           "Authenticate the Warehouse guard data on activation")
    if actors:
        q="    if (world==5u && !XgbaWarehouseTextPage(FALSE)) return FALSE;\n"
        s=_one(s,q,q+'    if (world==5u && !TreRead("tre.warehouse.actors.00",gXgbaWarehouseActorPage,5536u)) return FALSE;\n',
               "Copy only bounded actor art into private live work RAM")
        q="        !XgbaThreeWorldRoomResources(world,TRUE) ||"
        s=_one(s,q,'        (world==5u && !TreRead("tre.warehouse.actors.00",NULL,5536u)) ||\n'+q,
               "Refuse Warehouse arrival before requesting a warp if art is not authenticated")
    at="        !XgbaThreeWorldRoomResources(world,TRUE) ||"
    return _one(s,at,"        (world==5u && !XgbaWarehouseTextPage(TRUE)) ||\n"+at,
                "Refuse Warehouse arrival if the required event page is absent")

def actors_patch(s):
    anchor="static const struct SpritePalette sObjectEventSpritePalettes[] = {"
    bases=[0,2336,3136,3936,4736]
    lens=[9,3,3,3,3]
    patch="""#include "constants/layouts.h"
EWRAM_DATA ALIGNED(4) u8 gXgbaWarehouseActorPage[5536] = {0};
static EWRAM_DATA struct ObjectEventGraphicsInfo sWarehouseActorInfo[5] = {0};
static EWRAM_DATA struct SpriteFrameImage sWarehouseActorFrames[5][9] = {0};
static EWRAM_DATA bool8 sWarehouseActorInfoReady = FALSE;

static const struct ObjectEventGraphicsInfo *XgbaWarehouseActorGraphics(u16 id)
{
    static const u16 bases[]={0,2336,3136,3936,4736};
    static const u8 slots[]={PALSLOT_PLAYER,PALSLOT_NPC_1,PALSLOT_NPC_2,PALSLOT_NPC_2,PALSLOT_NPC_3};
    if (!sWarehouseActorInfoReady)
    {
        for (u8 i=0;i<5;i++)
        {
            sWarehouseActorInfo[i]=gObjectEventGraphicsInfo_RocketM;
            sWarehouseActorInfo[i].paletteTag=0x12E0u+(i==3u?2u:i);
            sWarehouseActorInfo[i].paletteSlot=slots[i];
            sWarehouseActorInfo[i].images=sWarehouseActorFrames[i];
            for (u8 j=0;j<9;j++)
            {
                sWarehouseActorFrames[i][j].data=gXgbaWarehouseActorPage+bases[i]+256u*(i && j>=3u ? 0u : j);
                sWarehouseActorFrames[i][j].size=256;
            }
        }
        sWarehouseActorInfoReady=TRUE;
    }
    return &sWarehouseActorInfo[id];
}

"""
    entries="".join(
        f"\n    {{(const u16 *)(gXgbaWarehouseActorPage+{base+count*256}),0x{0x12e0+i:X}}},"
        for i,(base,count) in enumerate(zip(bases,lens)) if i!=3)
    s=_one(s,anchor,patch+anchor+entries,"Use authentic warehouse actor colour banks")
    anchor="const struct ObjectEventGraphicsInfo *GetObjectEventGraphicsInfo(u16 graphicsId)\n{"
    return _one(s,anchor,anchor+"""
    if (gMapHeader.mapLayoutId == LAYOUT_XGBA_ROCKET_WAREHOUSE)
    {
        if (graphicsId==OBJ_EVENT_GFX_BRENDAN_NORMAL)
            return XgbaWarehouseActorGraphics(0);
        if (graphicsId>=0x0F11u && graphicsId<=0x0F14u)
            return XgbaWarehouseActorGraphics(graphicsId-0x0F10u);
    }
""","Localize the true Rocket avatar and recruits to this scene")
