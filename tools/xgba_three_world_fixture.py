#!/usr/bin/env python3
"""Build an opt-in Goldenrod + Burned Tower play route without ROM donor bytes."""
from __future__ import annotations
from contextlib import contextmanager, nullcontext
import argparse
import json
from pathlib import Path
import struct
import subprocess

import xgba_expansion_rocket_fixture as rocket
from xgba_expansion_source_adapter import patched_source, _one
import xgba_rocket_save_ui_witness as save_ui
import xgba_tre_sajadi_fixture as sajadi_fx
import xgba_three_world_route35 as route35_fx
import xgba_tre_warehouse_fixture as warehouse_fx
import xgba_new_campaign_fixture as new_campaign_fx
from xgba_tre_room_port import patched_field_camera
from xgba_tre_emerald_fixture import (tre_config, replace_text, patch_field_data,
                                     patch_menu, CLAIM_FLAG, RUNTIME)

CAMPAIGN_INC=Path(__file__).resolve().parents[1]/"integration/expansion/xgba_campaign_fly.inc"
STARTER_INC=CAMPAIGN_INC.with_name("xgba_campaign_starter.inc")
RUNTIME_3=RUNTIME.with_name("xgba_three_world_runtime.inc")
GOLD_NAME="XgbaGoldenrod"
GOLD_MAP="MAP_XGBA_GOLDENROD"
GOLD_LAYOUT="LAYOUT_XGBA_GOLDENROD"
GOLD_W, GOLD_H=58,46


@contextmanager
def goldenrod_shell(src, camp):
    groups=src/"data/maps/map_groups.json"
    layouts=src/"data/layouts/layouts.json"
    events=src/"data/event_scripts.s"
    og,ol,oe=(p.read_bytes() for p in (groups,layouts,events))
    g,l=json.loads(og),json.loads(ol)
    group=g["group_order"][camp.map_group]
    number=len(g[group])
    if number!=camp.map_number+1:
        raise ValueError("Unexpected fixture map ordering")
    native=len(l["layouts"])+1
    g[group].append(GOLD_NAME)
    donor=l["layouts"][-1]
    if donor["id"]!="LAYOUT_XGBA_ROCKET_CAMP": raise ValueError("Expected staged native route")
    dest_dir=src/"data/layouts"/GOLD_NAME
    map_dir=src/"data/maps"/GOLD_NAME
    scripts=f"""{GOLD_NAME}_MapScripts::
    .byte 0
XgbaGoldenrod_Talk::
    callnative XgbaGoldenrodOriginalEvent
    end
"""
    row=dict(donor,id=GOLD_LAYOUT,name=GOLD_NAME+"_Layout",width=GOLD_W,height=GOLD_H,
             blockdata_filepath=f"data/layouts/{GOLD_NAME}/map.bin")
    l["layouts"].append(row)
    original=json.loads((src/"data/maps"/camp.name/"map.json").read_text())
    original.update(name=GOLD_NAME,id=GOLD_MAP,layout=GOLD_LAYOUT,region_map_section="MAPSEC_PETALBURG_CITY")
    original["object_events"]=[dict(original["object_events"][0],x=39,y=22,script="XgbaGoldenrod_Talk")]
    made=[]
    try:
        for d in (dest_dir,map_dir):
            d.mkdir()
            made.append(d)
        (dest_dir/"map.bin").write_bytes(struct.pack("<H",0x3401)*(GOLD_W*GOLD_H))
        (map_dir/"map.json").write_text(json.dumps(original,indent=2)+"\n")
        (map_dir/"scripts.inc").write_text(scripts)
        events.write_text(oe.decode()+f'\n\t.include "data/maps/{GOLD_NAME}/scripts.inc"\n')
        groups.write_text(json.dumps(g,indent=2)+"\n")
        layouts.write_text(json.dumps(l,indent=2)+"\n")
        yield native, number
    finally:
        for p,b in ((groups,og),(layouts,ol),(events,oe)):p.write_bytes(b)
        for directory in reversed(made):
            for filename in ("map.json","scripts.inc","map.bin","header.inc","events.inc","connections.inc"):
                (directory/filename).unlink(missing_ok=True)
            directory.rmdir()


def fly(original,camp):
    # Preserve the native Fly UI and animation. Add one explicit second portal.
    s=patch_menu(original,camp)
    s=_one(s,"extern bool8 XgbaTreRoomStage(u8 group, u8 number);",
        "extern bool8 XgbaThreeWorldQueue(u8 world,u8 group,u8 number);","Three-world Fly preflight declaration")
    s=_one(s,"""    if (!XgbaTreRoomStage(MAP_GROUP(MAP_XGBA_ROCKET_CAMP), MAP_NUM(MAP_XGBA_ROCKET_CAMP)))
        return FALSE;
    CpuCopy16(XgbaTreRoomNpcArt(), gObjectEventPic_RocketM, 2336);
    return TRUE;""",
        """    return XgbaThreeWorldQueue(1, MAP_GROUP(MAP_XGBA_ROCKET_CAMP), MAP_NUM(MAP_XGBA_ROCKET_CAMP));""",
        "Keep the active room intact while staging the next one")
    s=_one(s,"        case MAP_INPUT_A_BUTTON:\n            if (XgbaRocketMenuIsCamp",
        """        case MAP_INPUT_A_BUTTON:
            if (sFlyMap->regionMap.mapSecId==MAPSEC_PETALBURG_CITY
                && !XgbaThreeWorldQueue(2, MAP_GROUP(MAP_XGBA_GOLDENROD), MAP_NUM(MAP_XGBA_GOLDENROD)))
                break;
            if (XgbaRocketMenuIsCamp""","Goldenrod Fly preflight")
    s=_one(s,"""            if (XgbaRocketMenuIsCamp(sFlyMap->regionMap.mapSecId)
                || XgbaRocketMenuIsHome""",
        """            if (sFlyMap->regionMap.mapSecId==MAPSEC_PETALBURG_CITY
                || XgbaRocketMenuIsCamp(sFlyMap->regionMap.mapSecId)
                || XgbaRocketMenuIsHome""","Explicit Goldenrod Fly menu slot")
    return _one(s,"                else if (XgbaRocketMenuIsHome(tempRegionMap->mapSecId))",
        """                else if (tempRegionMap->mapSecId==MAPSEC_PETALBURG_CITY)
                    SetWarpDestination(MAP_GROUP(MAP_XGBA_GOLDENROD),
                                      MAP_NUM(MAP_XGBA_GOLDENROD), WARP_ID_NONE, 39, 24);
                else if (XgbaRocketMenuIsHome(tempRegionMap->mapSecId))""","Goldenrod native Fly warp")


@contextmanager
def pallet_shell(src, firered_starter):
    # Emerald's native header table excludes REGION_KANTO. Use an
    # Emerald-compatible shell and stage the real Pallet layout externally.
    groups,layouts,events=(src/p for p in ("data/maps/map_groups.json",
        "data/layouts/layouts.json","data/event_scripts.s"))
    raw_g,raw_l,raw_e=(p.read_bytes() for p in (groups,layouts,events))
    g,l=json.loads(raw_g),json.loads(raw_l)
    name="XgbaPallet"
    native_layout=len(l["layouts"])+1
    group=g["group_order"][0]
    map_number=len(g[group])
    g[group].append(name)
    if l["layouts"][-1]["id"]!=GOLD_LAYOUT or native_layout!=788:
        raise ValueError("Campaign Pallet shell location drift")
    l["layouts"].append(dict(l["layouts"][-1],id="LAYOUT_XGBA_PALLET",
        name=name+"_Layout",width=24,height=20,blockdata_filepath=f"data/layouts/{name}/map.bin"))
    route=json.loads((src/"data/maps/PalletTown_Frlg/map.json").read_text())
    route.update(id="MAP_XGBA_PALLET",name=name,layout="LAYOUT_XGBA_PALLET",
        region="REGION_HOENN",connections=None,warp_events=[],coord_events=[],bg_events=[],object_events=[])
    if firered_starter:
        route["object_events"].append(dict(graphics_id="OBJ_EVENT_GFX_ROCKET_M",
            x=11,y=12,elevation=3,movement_type="MOVEMENT_TYPE_FACE_DOWN",
            movement_range_x=0,movement_range_y=0,trainer_type="TRAINER_TYPE_NONE",
            trainer_sight_or_berry_tree_id="0",script="XgbaCampaignOak",flag="0"))
    created=[]
    try:
        for d in (src/"data/layouts"/name,src/"data/maps"/name):
            d.mkdir()
            created.append(d)
        (created[0]/"map.bin").write_bytes(struct.pack("<H",0x3401)*(24*20))
        (created[1]/"map.json").write_text(json.dumps(route,indent=2)+"\n")
        scripts=f"{name}_MapScripts::\n    .byte 0\n"
        (created[1]/"scripts.inc").write_text(scripts+(campaign_oak_script() if firered_starter else ""))
        events.write_bytes(raw_e+f'\n\t.include "data/maps/{name}/scripts.inc"\n'.encode())
        groups.write_text(json.dumps(g,indent=2)+"\n")
        layouts.write_text(json.dumps(l,indent=2)+"\n")
        yield native_layout,map_number
    finally:
        groups.write_bytes(raw_g)
        layouts.write_bytes(raw_l)
        events.write_bytes(raw_e)
        for d in reversed(created):
            for filename in ("map.json","scripts.inc","map.bin","header.inc","events.inc","connections.inc"):
                (d/filename).unlink(missing_ok=True)
            d.rmdir()


@contextmanager
def new_bark_shell(src):
    groups,layouts,events=(src/p for p in ("data/maps/map_groups.json",
        "data/layouts/layouts.json","data/event_scripts.s"))
    raw_g,raw_l,raw_e=(p.read_bytes() for p in (groups,layouts,events))
    g,l=json.loads(raw_g),json.loads(raw_l)
    name="XgbaNewBark"
    native_layout=len(l["layouts"])+1
    group=g["group_order"][0]
    map_number=len(g[group])
    g[group].append(name)
    if l["layouts"][-1]["id"]!="LAYOUT_XGBA_PALLET" or native_layout!=789:
        raise ValueError("Campaign New Bark shell location drift")
    l["layouts"].append(dict(l["layouts"][-1],id="LAYOUT_XGBA_NEW_BARK",
        name=name+"_Layout",width=30,height=39,blockdata_filepath=f"data/layouts/{name}/map.bin"))
    route=json.loads((src/"data/maps/XgbaGoldenrod/map.json").read_text())
    elm=dict(route["object_events"][0],x=10,y=10,script="XgbaCampaignElm")
    route.update(id="MAP_XGBA_NEW_BARK",name=name,layout="LAYOUT_XGBA_NEW_BARK",
        region="REGION_HOENN",connections=None,warp_events=[],coord_events=[],bg_events=[],object_events=[elm])
    created=[]
    try:
        for d in (src/"data/layouts"/name,src/"data/maps"/name):
            d.mkdir()
            created.append(d)
        (created[0]/"map.bin").write_bytes(struct.pack("<H",0x3401)*(30*39))
        (created[1]/"map.json").write_text(json.dumps(route,indent=2)+"\n")
        script=campaign_oak_script().replace("Oak","Elm").replace("OAK:","ELM:").replace(
            "KANTO","JOHTO").replace("SQUIRTLE","CYNDAQUIL").replace("0x277","0x278")
        (created[1]/"scripts.inc").write_text(f"{name}_MapScripts::\n    .byte 0\n"+script)
        events.write_bytes(raw_e+f'\n\t.include "data/maps/{name}/scripts.inc"\n'.encode())
        groups.write_text(json.dumps(g,indent=2)+"\n")
        layouts.write_text(json.dumps(l,indent=2)+"\n")
        yield native_layout,map_number
    finally:
        groups.write_bytes(raw_g)
        layouts.write_bytes(raw_l)
        events.write_bytes(raw_e)
        for d in reversed(created):
            for filename in ("map.json","scripts.inc","map.bin","header.inc","events.inc","connections.inc"):
                (d/filename).unlink(missing_ok=True)
            d.rmdir()


def campaign_oak_script():
    return r"""

XgbaCampaignOak::
    lock
    faceplayer
    goto_if_set FLAG_UNUSED_0x277, XgbaCampaignOakAlready
    msgbox XgbaCampaignOakPrompt, MSGBOX_YESNO
    goto_if_eq VAR_RESULT, NO, XgbaCampaignOakLeave
    givemon SPECIES_SQUIRTLE, 5
    goto_if_eq VAR_RESULT, MON_GIVEN_TO_PC, XgbaCampaignOakPc
    goto_if_eq VAR_RESULT, MON_GIVEN_TO_PARTY, XgbaCampaignOakParty
    goto Common_EventScript_NoMoreRoomForPokemon

XgbaCampaignOakPc::
    setflag FLAG_UNUSED_0x277
    msgbox XgbaCampaignOakBoxed, MSGBOX_DEFAULT
    release
    end

XgbaCampaignOakParty::
    setflag FLAG_UNUSED_0x277
    msgbox XgbaCampaignOakJoined, MSGBOX_DEFAULT
    release
    end

XgbaCampaignOakAlready::
    callnative XgbaCampaignObserveOakDuplicate
    msgbox XgbaCampaignOakRepeat, MSGBOX_DEFAULT
    release
    end

XgbaCampaignOakLeave::
    release
    end

XgbaCampaignOakPrompt::
    .string "OAK: Welcome to KANTO!\nWould you like SQUIRTLE?$"
XgbaCampaignOakBoxed::
    .string "SQUIRTLE was sent to your PC.\nYour party is unchanged.$"
XgbaCampaignOakJoined::
    .string "SQUIRTLE joined your party!$"
XgbaCampaignOakRepeat::
    .string "OAK: SQUIRTLE will have\nplenty to see on your journey.$"
"""


def campaign_runtime(src, firered_starter, johto_starter):
    line='    {"hns.goldenrod.grid.00","hns.goldenrod.border.00","hns.goldenrod.layers.00","hns.goldenrod.palette.00",\n     "hns.goldenrod.primary.00","hns.goldenrod.secondary.00",2668u,512u},'
    row='    {"fr.pallet.grid.00","fr.pallet.border.00","fr.pallet.layers.00","fr.pallet.palette.00",\n     "fr.pallet.primary.00","fr.pallet.secondary.00",480u,512u},'
    if johto_starter:
        row+='\n    {"hns.newbark.grid.00","hns.newbark.border.00","hns.newbark.layers.00","hns.newbark.palette.00",\n'
        row+='     "hns.newbark.primary.00","hns.newbark.secondary.00",1170u,512u},'
    result=_one(src,line,line+"\n"+row,"Pallet protected sidecar descriptor")
    if not firered_starter:
        return result
    activate='    sWorldGroup=group;\n    sWorldMap=number;'
    result=_one(result,activate,
        '    if (world==3u && !TreRead("fr.pallet.oak.00",gObjectEventPic_RocketM,2336u))\n'
        '        return FALSE;\n'+activate,"Load Oak in the reused external object slot")
    if johto_starter:
        result=_one(result,activate,
            '    if (world==4u && !TreRead("hns.newbark.elm.00",gObjectEventPic_RocketM,2336u))\n'
            '        return FALSE;\n'+activate,"Load Elm in the reused external object slot")
    return _one(result,'    if (!XgbaThreeWorldRoomResources(world,TRUE) ||',
        '    if ((world==3u && !TreRead("fr.pallet.oak.00",NULL,2336u)) ||\n'
        + ('        (world==4u && !TreRead("hns.newbark.elm.00",NULL,2336u)) ||\n' if johto_starter else "")
        + '        !XgbaThreeWorldRoomResources(world,TRUE) ||',
        "Refuse before travel without authenticated professor graphics")



def campaign_fly(original, johto_starter, campaign_map_art, monomyth=False, unbound=False, athanto_chart=False, whole_rocket=False):
    anchor="static void CB_HandleFlyMapInput(void)\n{"
    toggle="#define XGBA_CAMPAIGN_JOHTO_STARTER\n" if johto_starter else ""
    if monomyth: toggle+="#define XGBA_CAMPAIGN_MONOMYTH\n"
    if unbound: toggle+="#define XGBA_CAMPAIGN_UNBOUND\n"
    if whole_rocket: toggle+="#define XGBA_WHOLE_ROCKET_HOP\n"
    if athanto_chart: toggle+="#define XGBA_CAMPAIGN_ATHANTO_CHART\n"
    if campaign_map_art:
        toggle+="#define XGBA_CAMPAIGN_MAP_ART\n"
        original=_one(original,
            """    [WIN_FLY_TO_WHERE] = {
        .bg = 0,
        .tilemapLeft = 1,
        .tilemapTop = 18,
        .width = 14,
        .height = 2,
        .paletteNum = 15,
        .baseBlock = 0x49
    },""",
            """    [WIN_FLY_TO_WHERE] = {
        .bg = 0,
        .tilemapLeft = 1,
        .tilemapTop = 17,
        .width = 14,
        .height = 2,
        .paletteNum = 15,
        .baseBlock = 0x80
    },""", "Align the framed campaign footer with the stock destination window")
    result=_one(original,anchor,toggle+f'#include "{CAMPAIGN_INC.as_posix()}"\n\n'+anchor,
                "Native campaign Fly input implementation")
    result=_one(result,"static void CB_FadeInFlyMap(void);",
                "static void CB_FadeInFlyMap(void);\nstatic void XgbaCampaignBegin(void);",
                "Campaign menu initializer declaration")
    result=_one(result,"        SetFlyMapCallback(CB_FadeInFlyMap);",
                "        XgbaCampaignBegin();\n        SetFlyMapCallback(CB_FadeInFlyMap);",
                "Initialize campaign menu from native map")
    result=_one(result,"        switch (DoRegionMapInputCallback())",
                "        if (XgbaCampaignHandleInput())\n            return;\n        switch (DoRegionMapInputCallback())",
                "Route L/R through native Fly callback")
    if campaign_map_art:
        result=_one(result,"static void VBlankCB_FlyMap(void);",
                    "static void VBlankCB_FlyMap(void);\nstatic void XgbaCampaignFlyAfterVBlank(void);\nstatic bool8 XgbaCampaignTickScene(void);",
                    "Declare native campaign display-gate callbacks")
        result=_one(result,"    TransferPlttBuffer();\n}\n\nstatic void CB2_FlyMap",
                    "    TransferPlttBuffer();\n    XgbaCampaignFlyAfterVBlank();\n}\n\nstatic void CB2_FlyMap",
                    "Keep hidden backdrop black after the real palette transfer")
        result=_one(result,"""        SetGpuRegBits(REG_OFFSET_DISPCNT, DISPCNT_OBJ_1D_MAP | DISPCNT_OBJ_ON);
        ShowBg(0);
        ShowBg(1);
        ShowBg(2);
        XgbaCampaignBegin();""",
                    """        XgbaCampaignBegin();""",
                    "Never show the stock chart, footer or indicators in campaign mode before composition")
        result=_one(result,"static void CB_FadeInFlyMap(void)\n{",
                    "static void CB_FadeInFlyMap(void)\n{\n    if (XgbaCampaignTickScene())\n        return;",
                    "Compose/authenticate the first map before the native fade")
    return _one(result,"                if (XgbaRocketMenuIsCamp(tempRegionMap->mapSecId))",
                "                if (sXgbaCampaignPicking)\n                    XgbaCampaignSetWarp();\n                else if (XgbaRocketMenuIsCamp(tempRegionMap->mapSecId))",
                "Keep native Fly animation and warp dispatch")


def campaign_field(original):
    call="    XgbaThreeWorldBindDestination(gSaveBlock1Ptr->location.mapGroup,gSaveBlock1Ptr->location.mapNum);"
    result=_one(original,"static void InitMapLayoutData(const struct MapHeader *mapHeader)\n{",
                "extern void XgbaCampaignRecordArrival(u8 group, u8 number);\n"
                "static void InitMapLayoutData(const struct MapHeader *mapHeader)\n{",
                "Campaign native arrival declaration")
    return _one(result,call,call+"\n    if (!XgbaThreeWorldLoadPending())\n        XgbaCampaignRecordArrival(gSaveBlock1Ptr->location.mapGroup,gSaveBlock1Ptr->location.mapNum);",
                "Mark campaign towns on actual map initialization")


def campaign_birch_object(original):
    rows=json.loads(original)
    targets=[o for o in rows["object_events"] if o.get("local_id")=="LOCALID_LITTLEROOT_BIRCH"]
    if len(targets)!=1 or targets[0]["graphics_id"]!="OBJ_EVENT_GFX_PROF_BIRCH":
        raise ValueError("Pinned Littleroot Birch object drift")
    targets[0].update(x=10,y=5,movement_type="MOVEMENT_TYPE_FACE_UP",
        movement_range_x=0,movement_range_y=0,script="XgbaCampaignBirch",flag="0")
    return json.dumps(rows,indent=2)+"\n"


def campaign_birch_script(original):
    return original+r"""

XgbaCampaignBirch::
    lock
    faceplayer
    goto_if_set FLAG_UNUSED_0x276, XgbaCampaignBirchAlready
    msgbox XgbaCampaignBirchPrompt, MSGBOX_YESNO
    goto_if_eq VAR_RESULT, NO, XgbaCampaignBirchLeave
    givemon SPECIES_TREECKO, 5
    goto_if_eq VAR_RESULT, MON_GIVEN_TO_PC, XgbaCampaignBirchPc
    goto_if_eq VAR_RESULT, MON_GIVEN_TO_PARTY, XgbaCampaignBirchParty
    goto Common_EventScript_NoMoreRoomForPokemon

XgbaCampaignBirchPc::
    setflag FLAG_UNUSED_0x276
    msgbox XgbaCampaignBirchBoxed, MSGBOX_DEFAULT
    release
    end

XgbaCampaignBirchParty::
    setflag FLAG_UNUSED_0x276
    msgbox XgbaCampaignBirchJoined, MSGBOX_DEFAULT
    release
    end

XgbaCampaignBirchAlready::
    callnative XgbaCampaignObserveStarterDuplicate
    msgbox XgbaCampaignBirchRepeat, MSGBOX_DEFAULT
    release
    end

XgbaCampaignBirchLeave::
    release
    end

XgbaCampaignBirchPrompt::
    .string "BIRCH: Your journey in HOENN\nstarts here. Take TREECKO?$"
XgbaCampaignBirchBoxed::
    .string "TREECKO was sent to your PC.\nYour party is unchanged.$"
XgbaCampaignBirchJoined::
    .string "TREECKO joined your party!$"
XgbaCampaignBirchRepeat::
    .string "BIRCH: Look after TREECKO\nwherever your journey takes you.$"
"""


def campaign_starter_overworld(original, firered_starter, johto_starter):
    result=_one(original,"static void XgbaRocketObserveField(void)\n{",
        ("#define XGBA_CAMPAIGN_FIRERED_STARTER\n" if firered_starter else "")+
        ("#define XGBA_CAMPAIGN_JOHTO_STARTER\n" if johto_starter else "")+
        f'#include "{STARTER_INC.as_posix()}"\n\n'
        "static void XgbaRocketObserveField(void)\n{\n    XgbaCampaignObserveStarter();",
        "Read live native PC and Pokédex on field frames")
    anchor="    WarpIntoMap();\n    XgbaExpansionLiveStage(4u);"
    return _one(result,anchor,"""    /* Acceptance setup only: bring a full travelling party.
     * The Hoenn starter is never seeded; the player must claim it. */
    for (u8 i=0;i<5u;++i)
        ScriptGiveMon(SPECIES_POOCHYENA,5,ITEM_NONE);
"""+anchor,"Arrival test brings six existing Pokémon")


def audit_campaign_flags(src, starter, firered_starter, johto_starter, new_donor=False):
    flags=src/"include/constants/flags.h"
    for i in range(0x271,0x27C if new_donor else 0x279 if johto_starter else 0x278 if firered_starter else 0x277 if starter else 0x276):
        name=f"FLAG_UNUSED_0x{i:X}"
        if not any(line.split()[:3]==["#define",name,f"0x{i:X}"] and "Unused Flag" in line
                   for line in flags.read_text().splitlines()):
            raise ValueError(f"Campaign flag not reserved: {name}")
        for directory in ("src","data"):
            for path in (src/directory).rglob("*"):
                if path.suffix in (".c",".h",".inc",".s",".json") and name in path.read_text(errors="replace"):
                    raise ValueError(f"Campaign flag referenced by stock source: {name}: {path}")



def field(original,camp,gold,route):
    s=patch_field_data(original,camp)
    s=_one(s,f'#include "{RUNTIME.as_posix()}"',
        f'#include "{RUNTIME_3.as_posix()}"',"Load shared three-world staging")
    layouts=(camp.layout_id,gold,*(v[0] for v in route.values()))
    for header in ("gMapHeader.","mapHeader->"):
        field_id=header+"mapLayoutId"
        for op,joiner in (("=="," || "),("!="," && ")):
            expr=joiner.join(f"{field_id} {op} {i}" for i in layouts)
            s=s.replace(f"{field_id} {op} {camp.layout_id}",f"({expr})")
    s=_one(s, ' && XgbaTreRoomGrid() != NULL\n        && TreRead("tre.burned.map.00", sTreGrid, sizeof(sTreGrid)))\n    {\n        InitBackupMapLayoutData(XgbaTreRoomGrid(), mapLayout->width, mapLayout->height);\n    }',
           ')\n        XgbaThreeWorldLoadGrid(mapLayout->width,mapLayout->height);', "Copy authenticated grid directly into native layout")
    s=_one(s, 'XgbaTreRoomGrid() != NULL', 'XgbaThreeWorldLoaded()', "Use shared layout state")
    texture="    if (XgbaExpansionTryTilesetCopy(tileset, numTiles, offset))\n        return;"
    if s.count(texture)!=2:
        raise ValueError("Drift in native tileset copy entrypoints")
    s=s.replace(texture, texture+"\n    if (XgbaThreeWorldNeedsForeignTiles())\n    {\n        XgbaThreeWorldNoteLoadFailure();\n        return;\n    }")
    return _one(s, "    InitBackupMapLayoutConnections(mapHeader);",
        "    InitBackupMapLayoutConnections(mapHeader);","Existing warped-map connection lifecycle").replace(
        "    InitBackupMapLayoutData(mapLayout->map, mapLayout->width, mapLayout->height);\n    if ((mapHeader->mapLayoutId",
        "    XgbaThreeWorldBindDestination(gSaveBlock1Ptr->location.mapGroup,gSaveBlock1Ptr->location.mapNum);\n"
        "    InitBackupMapLayoutData(mapLayout->map, mapLayout->width, mapLayout->height);\n    if ((mapHeader->mapLayoutId",1)


def tile_animations(original):
    anchor="void InitTilesetAnimations(void)\n{"
    hooked=_one(original,anchor,"extern bool8 XgbaThreeWorldOwnsTileBanks(void);\n\n"+anchor,
                "Foreign tile bank ownership declaration")
    for kind in ("primary","secondary"):
        guard=f"    if (gMapHeader.mapLayout->{kind}Tileset && gMapHeader.mapLayout->{kind}Tileset->callback)"
        hooked=_one(hooked,guard,guard.replace("if (","if (!XgbaThreeWorldOwnsTileBanks() && ",1),
                    f"Prevent stock {kind} animation callbacks writing into donor tile banks")
    return hooked


def imported_initial_load(original, campaigns=False):
    anchor="static bool32 LoadMapInStepsLocal(u8 *state, bool32 a2)\n{"
    helper="""#include "dma3.h"
extern void XgbaExpansionGraphicsPoll(void);
extern bool8 XgbaThreeWorldRecoverInitialLoad(struct WarpData *warp);
extern bool8 XgbaThreeWorldCommitInitialLoad(void);
extern bool8 XgbaThreeWorldColdFallbackPending(void);

static bool8 XgbaRollbackBeforeField(u8 *state)
{
    if (!XgbaThreeWorldRecoverInitialLoad(&sWarpDestination))
        return FALSE;
    ClearDma3Requests();
    XgbaExpansionGraphicsPoll();
    WarpIntoMap();
    *state=0;
    return TRUE;
}

"""
    if campaigns:
        helper="extern void XgbaCampaignRecordArrival(u8 group,u8 number);\n"+helper
    out=_one(original,anchor,helper+anchor,"Install recovery before native field publication")
    a=out.index(anchor)
    b=out.index("static bool32 ReturnToFieldLocal(u8 *state)\n{",a)
    chunk=out[a:b]
    for call in ("LoadMapFromWarp(a2);", "CopyPrimaryTilesetToVram(gMapHeader.mapLayout);",
                 "CopySecondaryTilesetToVram(gMapHeader.mapLayout);"):
        chunk=_one(chunk,"        "+call,
            "        "+call+"\n        if (XgbaRollbackBeforeField(state))\n            break;",
            "Recover native initial load when a real map read failed")
    commit="            XgbaThreeWorldCommitInitialLoad();"
    if campaigns:
        commit="""            bool8 preserveVisits=XgbaThreeWorldColdFallbackPending();
            if (XgbaThreeWorldCommitInitialLoad())
                XgbaCampaignRecordArrival(preserveVisits?255u:gSaveBlock1Ptr->location.mapGroup,
                                          preserveVisits?255u:gSaveBlock1Ptr->location.mapNum);"""
    chunk=_one(chunk,"            LoadMapTilesetPalettes(gMapHeader.mapLayout);",
            "            XgbaExpansionGraphicsPoll();\n            LoadMapTilesetPalettes(gMapHeader.mapLayout);\n"+commit,
            "Commit after both tile banks and palette are ready, before any map draw")
    return out[:a]+chunk+out[b:]



COLD_RECOVERY_SCRIPT = r"""

XgbaColdRecoveryMessage::
    lockall
    msgbox XgbaColdRecoveryText, MSGBOX_DEFAULT
    releaseall
    end

XgbaColdRecoveryText::
    .string "The saved map is unavailable.\p"
    .string "Recovery mode. Saving is off.\p"
    .string "Restore its content pack, then\n"
    .string "restart to resume your save.$"
"""


def imported_cold_start_menu(original):
    anchor="static void BuildNormalStartMenu(void)\n{"
    out=_one(original,anchor,"extern bool8 XgbaThreeWorldColdReadOnly(void);\n\n"+anchor,
              "Declare the recovery read-only state in native menu")
    add="    AddStartMenuAction(MENU_ACTION_SAVE);"
    if out.count(add)!=2:
        raise ValueError("Drift in native field Save menu entries")
    return out.replace(add,"    if (!XgbaThreeWorldColdReadOnly())\n    "+add)


def imported_cold_guard_save(original):
    handle="u8 HandleSavingData(u8 saveType)\n{"
    attempt="u8 TrySavingData(u8 saveType)\n{"
    refuse="\n    if (XgbaThreeWorldColdReadOnly())\n        return SAVE_STATUS_ERROR;"
    out=_one(original,handle,"extern bool8 XgbaThreeWorldColdReadOnly(void);\n\n"+handle+refuse,
             "Never overwrite native save slots from a recovery field")
    return _one(out,attempt,attempt+refuse,"Never show ordinary successful save result in read-only recovery")


def imported_cold_load(original):
    anchor="void CB2_ContinueSavedGame(void)\n{"
    helper="""#include "dma3.h"
extern void XgbaThreeWorldBeginColdLoad(s8 group,s8 number);
extern bool8 XgbaThreeWorldColdLoadPending(void);
extern bool8 XgbaThreeWorldLoadFailed(void);
extern bool8 XgbaThreeWorldRecoverInitialLoad(struct WarpData *warp);
extern bool8 XgbaThreeWorldCommitInitialLoad(void);
extern void XgbaExpansionGraphicsPoll(void);
extern void XgbaCampaignRecordArrival(u8 group,u8 number);

extern const u8 XgbaColdRecoveryMessage[];

static void XgbaColdRecoveryField(void)
{
    FieldCB_FadeTryShowMapPopup();
    ScriptContext_SetupScript(XgbaColdRecoveryMessage);
}

static bool8 XgbaRecoverColdContinue(void)
{
    if (!XgbaThreeWorldColdLoadPending() || !XgbaThreeWorldRecoverInitialLoad(&sWarpDestination))
        return FALSE;
    ClearDma3Requests();
    XgbaExpansionGraphicsPoll();
    WarpIntoMap();
    gFieldCallback=XgbaColdRecoveryField;
    gFieldCallback2=NULL;
    SetMainCallback2(CB2_LoadMap);
    return TRUE;
}

"""
    out=_one(original,anchor,helper+anchor,"Cold local Continue transition gate")
    a=out.index(anchor)
    b=out.index("static void FieldClearVBlankHBlankCallbacks(void)\n{",a)
    c=out[a:b]
    c=_one(c,"    LoadSaveblockMapHeader();","""    LoadSaveblockMapHeader();
    if (!UseContinueGameWarp())
        XgbaThreeWorldBeginColdLoad(gSaveBlock1Ptr->location.mapGroup,gSaveBlock1Ptr->location.mapNum);""",
        "Only direct stock Continue from a known imported saved location")
    c=_one(c,"    InitMatchCallCounters();","""    InitMatchCallCounters();
    if (XgbaRecoverColdContinue())
        return;""","Handle failed map-grid or activation read before field callback")
    out=out[:a]+c+out[b:]
    a=out.index("static bool32 ReturnToFieldLocal(u8 *state)\n{")
    b=out.index("static bool32 ReturnToFieldLink(u8 *state)\n{",a)
    c=out[a:b]
    c=_one(c,"        InitViewGraphics();","""        InitViewGraphics();
        if (XgbaRecoverColdContinue())
            return FALSE;""","Turn failed cold tileset upload into safe included field reload")
    c=_one(c,"    case 2:\n        if (RunFieldCallback())","""    case 2:
        if (XgbaThreeWorldColdLoadPending())
        {
            if (FreeTempTileDataBuffersIfPossible())
                break;
            XgbaExpansionGraphicsPoll();
            if (XgbaThreeWorldCommitInitialLoad())
                XgbaCampaignRecordArrival(255u,255u); /* restore existing flags, do not create a visit */
        }
        if (RunFieldCallback())""","Wait for authentic tile uploads before cold Continue reveals control")
    out=out[:a]+c+out[b:]
    # A cold texture read can fail before the normal field code runs its
    # callback. Do not put the incomplete art on the map renderer at all.
    a=out.index("static void InitMapView(void)\n{")
    b=out.index("\n}\n",a)+3
    c=out[a:b]
    c=_one(c,"    CopyMapTilesetsToVram(gMapHeader.mapLayout);","""    CopyMapTilesetsToVram(gMapHeader.mapLayout);
    if (XgbaThreeWorldColdLoadPending() && XgbaThreeWorldLoadFailed())
        return;""","Check actual native tile upload results before DrawWholeMapView")
    # This earlier function only needs two field-module declarations.
    c="extern bool8 XgbaThreeWorldColdLoadPending(void);\nextern bool8 XgbaThreeWorldLoadFailed(void);\n"+c
    return out[:a]+c+out[b:]


def overworld(original,campaigns=False):
    s=rocket.rocket_observers(rocket.fly_prerequisites(original),"emerald")
    s=_one(s, "    if (!IS_FRLG)\n        ScriptGiveMon(SPECIES_TAILLOW, 5, ITEM_NONE);",
       '    StringCopy(gSaveBlock2Ptr->playerName, COMPOUND_STRING("PLAYER"));\n'
       '    if (!IS_FRLG)\n        ScriptGiveMon(SPECIES_TAILLOW, 5, ITEM_NONE);',
       "Initialize name placeholder in synthetic new-game setup only")
    s=_one(s,"static void XgbaRocketObserveField(void)\n{",
      "extern void XgbaThreeWorldObserveParty(void);\n"
      "static void XgbaRocketObserveField(void)\n{\n    XgbaThreeWorldObserveParty();",
      "Record the actual gameplay party across the three worlds")
    s=_one(s,"void WarpIntoMap(void)\n{\n    ApplyCurrentWarp();",
        """extern bool8 XgbaThreeWorldPrepareWarp(s8 group,s8 number,bool8 *sourceReady);

void WarpIntoMap(void)
{
    bool8 sourceReady;
    if (!XgbaThreeWorldPrepareWarp(sWarpDestination.mapGroup,sWarpDestination.mapNum,&sourceReady))
    {
        if (sourceReady)
        {
            /* SetWarpDestination takes s8 coordinates, but WarpData stores s16. */
            sWarpDestination=gSaveBlock1Ptr->location;
            sWarpDestination.warpId=WARP_ID_NONE;
            sWarpDestination.x=gSaveBlock1Ptr->pos.x;
            sWarpDestination.y=gSaveBlock1Ptr->pos.y;
        }
        else
            /* Both foreign rooms are unavailable. Use the included stock map;
             * never publish an external shell as a playable recovery. */
            SetWarpDestination(MAP_GROUP(MAP_LITTLEROOT_TOWN),MAP_NUM(MAP_LITTLEROOT_TOWN),WARP_ID_NONE,11,8);
    }
    ApplyCurrentWarp();""", "Refuse incomplete donor activation before native location commit")
    return imported_initial_load(s,campaigns).replace(f"FlagGet({rocket.FLAG})",f"FlagGet({CLAIM_FLAG})")

def campaign_rocket_start(original):
    anchor="    WarpIntoMap();\n    XgbaExpansionLiveStage(4u);"
    return _one(original,anchor,"""    /* Burned Tower is a Rocket campaign fixture landing, not the
     * original TRE story opening. Authenticate before choosing it. */
    extern bool8 XgbaThreeWorldQueue(u8 world, u8 group, u8 number);
    if (XgbaThreeWorldQueue(1, MAP_GROUP(MAP_XGBA_ROCKET_CAMP), MAP_NUM(MAP_XGBA_ROCKET_CAMP)))
        SetWarpDestination(MAP_GROUP(MAP_XGBA_ROCKET_CAMP),
                           MAP_NUM(MAP_XGBA_ROCKET_CAMP), WARP_ID_NONE, 14, 5);
"""+anchor,"Authenticate and choose Rocket-first no-Flash landing")



def campaign_wild_battle(original):
    anchor="void BattleSetup_StartWildBattle(void)\n{"
    return _one(original,anchor,"""EWRAM_DATA volatile u32 gXgbaCampaignWildWitness[8] = {0};
"""+anchor+"""
    if (gSaveBlock1Ptr->location.mapGroup == MAP_GROUP(MAP_ROUTE101)
        && gSaveBlock1Ptr->location.mapNum == MAP_NUM(MAP_ROUTE101))
    {
        ++gXgbaCampaignWildWitness[0];
        gXgbaCampaignWildWitness[1] = GetMonData(&gEnemyParty[0], MON_DATA_SPECIES);
        gXgbaCampaignWildWitness[2] = GetMonData(&gEnemyParty[0], MON_DATA_PERSONALITY);
    }
""","Observe normal Route 101 grass encounter without altering it")


def campaign_catch_overworld(original):
    original=_one(original,f'#include "{STARTER_INC.as_posix()}"',
        f'#define XGBA_CAMPAIGN_WILD_CATCH\n#include "{STARTER_INC.as_posix()}"',
        "Observe the caught Pokémon in the actual PC storage")
    anchor="    WarpIntoMap();\n    XgbaExpansionLiveStage(4u);"
    return _one(original,anchor,"""    /* Acceptance-only deterministic ball; the encounter and catch
     * still use the native grass RNG, player Bag and Ball scripts. */
    AddBagItem(ITEM_MASTER_BALL, 1);
    FlagSet(FLAG_HIDE_ROUTE_101_BIRCH_ZIGZAGOON_BATTLE);
    FlagSet(FLAG_HIDE_ROUTE_101_ZIGZAGOON);
"""+anchor,"Provide native ball for the opt-in capture harness")



def build(src, sajadi=False, route35=False, bryan=False, kim=False, mixed=False, campaigns=False, campaign_starter=False, campaign_firered_starter=False, campaign_johto_starter=False, campaign_map_art=False, campaign_rocket_first=False, campaign_wild_catch=False, campaign_rocket_warehouse=False, campaign_monomyth=False, campaign_unbound=False, warehouse_actors_rom=None, athanto_chart=False, whole_rocket=False):
    if campaigns:
        if sajadi or route35 or bryan or kim or mixed:
            raise ValueError("Campaigns is an independent bounded fixture, not the mixed-battle build")
        audit_campaign_flags(src, campaign_starter, campaign_firered_starter, campaign_johto_starter)
    with patched_source(src,"emerald",overworld_play=True,fly_ui_witness=True), tre_config():
        with rocket.overlay(src,"emerald") as camp, goldenrod_shell(src,camp) as (gold,number), (
                pallet_shell(src,campaign_firered_starter) if campaigns else nullcontext(None)) as pallet, (
                new_bark_shell(src) if campaign_johto_starter else nullcontext(None)) as new_bark, (
                warehouse_fx.shell(src, warehouse_actors_rom) if campaign_rocket_warehouse else nullcontext(None)) as warehouse, (
                new_campaign_fx.shells(src,campaign_monomyth,campaign_unbound)) as imports, (
                route35_fx.shells(src,camp,route35,bryan,kim,mixed)) as route:
            base={
                src/"data/maps"/camp.name/"scripts.inc":lambda s:s.replace(
                    "    msgbox XgbaTreReward_Intro","    callnative XgbaTreOriginalIntro").replace(
                    "    msgbox XgbaTreReward_Gift","    callnative XgbaTreOriginalGift").replace(
                    "    msgbox XgbaTreReward_Info","    callnative XgbaTreOriginalRepeat"),

                src/"include/constants/tms_hms.h":lambda s:_one(s,"    F(OVERHEAT)\n","    F(OVERHEAT) \\\n    F(WILL_O_WISP)\n","semantic TM51"),
                src/"src/fieldmap.c":lambda s: field(s,camp,gold,route),
                src/"src/field_camera.c":patched_field_camera,
                src/"src/tileset_anims.c":tile_animations,
                src/"src/region_map.c":lambda s:fly(s,camp),
                src/"src/event_object_movement.c":lambda s:rocket.load_rocket_external_palette(rocket.object_reload_observers(s)),
                src/"src/field_effect.c":rocket.travel_observers,
                src/"src/overworld.c":overworld,
                src/"src/start_menu.c":save_ui.observe_native_save,
                src/"src/main_menu.c":save_ui.observe_native_continue,
                src/"src/main.c":save_ui.preserve_stock_cold_boot,
                src/"src/intro.c":save_ui.protect_page_during_title,
                RUNTIME_3:lambda s:s.replace("XGBA_HNS_NPC_HEADER",str(RUNTIME_3.with_name("xgba_hns_npc_runtime.h"))),
            }
            if sajadi:
                for path,edit in sajadi_fx.changes(src,camp,bryan,kim,mixed).items():
                    prev=base.get(path,lambda s:s)
                    base[path]=lambda s,e=edit,p=prev:e(p(s))
                path=src/"data/maps"/camp.name/"scripts.inc"
                pending=base[path]
                base[path]=lambda s:pending(s)+sajadi_fx.SCRIPTS
                base[RUNTIME_3]=lambda s:(
                    "#define XGBA_IMPORTED_TRAINERS\n"+("#define XGBA_IMPORTED_TRAINER_SLOT2\n" if kim and not mixed else "")
                    + ("#define XGBA_MIXED_KIM\n" if mixed else "")
                    + s.replace("XGBA_HNS_NPC_HEADER",str(RUNTIME_3.with_name("xgba_hns_npc_runtime.h")))
                       .replace("XGBA_IMPORTED_TRAINER_HEADER",str(RUNTIME_3.with_name("xgba_three_world_trainer_runtime.h"))))
                shared=RUNTIME_3.with_name("xgba_three_world_trainer_runtime.h")
                base[shared]=lambda s:s.replace("    /* XGBA_TRAINER_ROWS */",sajadi_fx.runtime_rows(sajadi_fx.TRAINERS+((sajadi_fx.BRYAN,) if bryan else ())+((dict(sajadi_fx.KIM,stock_field=mixed),) if kim else ()),field_slots=2 if kim and not mixed else 1))
                base[src/"src/overworld.c"]=lambda s:sajadi_fx.lead(overworld(s)).replace(
                    "extern void XgbaThreeWorldObserveParty(void);",
                    "extern void XgbaImportedTrainerObserveDefeat(void);\nextern void XgbaThreeWorldObserveParty(void);").replace(
                    "    XgbaThreeWorldObserveParty();","    XgbaThreeWorldObserveParty();\n    XgbaImportedTrainerObserveDefeat();")
                base[src/"src/event_object_movement.c"]=lambda s:_one(
                    rocket.load_rocket_external_palette(rocket.object_reload_observers(s)),
                    "static const struct SpritePalette sObjectEventSpritePalettes[] = {",
                    "extern u16 gObjectEventPic_XgbaImportedTrainer[];\n"+
                    ("extern u16 gObjectEventPic_XgbaImportedTrainer2[];\n" if kim and not mixed else "")+
                    "static const struct SpritePalette sObjectEventSpritePalettes[] = {\n"
                    "    {gObjectEventPic_XgbaImportedTrainer+1152, "+sajadi_fx.OBJ_TAG+"},"+
                    ("\n    {gObjectEventPic_XgbaImportedTrainer2+1152, "+sajadi_fx.OBJ_TAG_2+"}," if kim and not mixed else ""),
                    "Sajadi external field palette")
            if bryan:
                previous_overworld=base[src/"src/overworld.c"]
                base[src/"src/overworld.c"]=lambda s:previous_overworld(s).replace("MOVE_PSYCHIC, 0","MOVE_POWER_GEM, 0")
            if route35:
                previous=base[RUNTIME_3]
                base[RUNTIME_3]=lambda s:"#define XGBA_ROUTE35_FIXTURE\n"+previous(s)
            if campaigns:
                base[src/"src/overworld.c"]=lambda s:overworld(s,True)
                base[src/"src/region_map.c"]=lambda s:campaign_fly(fly(s,camp),campaign_johto_starter,campaign_map_art,campaign_monomyth,campaign_unbound,athanto_chart,whole_rocket)
                base[src/"src/fieldmap.c"]=lambda s:campaign_field(field(s,camp,gold,{**route,"pallet":pallet,**({"newbark":new_bark} if new_bark else {}),**({"warehouse":warehouse} if warehouse else {}),**imports}))
                prev=base[RUNTIME_3]
                base[RUNTIME_3]=lambda s:campaign_runtime(prev(s),campaign_firered_starter,campaign_johto_starter)
                if campaign_starter:
                    base[src/"data/maps/LittlerootTown/map.json"]=campaign_birch_object
                    base[src/"data/maps/LittlerootTown/scripts.inc"]=campaign_birch_script
                    base[src/"src/overworld.c"]=lambda s:campaign_starter_overworld(overworld(s,True),campaign_firered_starter,campaign_johto_starter)
                if campaign_rocket_first:
                    start=base[src/"src/overworld.c"]
                    base[src/"src/overworld.c"]=lambda s:campaign_rocket_start(start(s))
                if campaign_wild_catch:
                    start_catch=base[src/"src/overworld.c"]
                    base[src/"src/overworld.c"]=lambda s:campaign_catch_overworld(start_catch(s))
                    base[src/"src/battle_setup.c"]=campaign_wild_battle
                if warehouse:
                    prev_open=base[src/"src/overworld.c"]
                    prev_runtime=base[RUNTIME_3]
                    base[src/"src/overworld.c"]=lambda s:warehouse_fx.overworld(prev_open(s))
                    base[RUNTIME_3]=lambda s:warehouse_fx.runtime(prev_runtime(s),bool(warehouse_actors_rom))
                    if warehouse_actors_rom:
                        prev_actor=base[src/"src/event_object_movement.c"]
                        base[src/"src/event_object_movement.c"]=lambda s:warehouse_fx.actors_patch(prev_actor(s))
                if imports:
                    old_cold_overworld=base[src/"src/overworld.c"]
                    base[src/"src/overworld.c"]=lambda s:imported_cold_load(old_cold_overworld(s))
                    base[src/"src/start_menu.c"]=lambda s:imported_cold_start_menu(save_ui.observe_native_save(s))
                    base[src/"src/save.c"]=imported_cold_guard_save
                    event_path=src/"data/event_scripts.s"
                    old_cold_scripts=base.get(event_path,lambda s:s)
                    base[event_path]=lambda s:old_cold_scripts(s)+COLD_RECOVERY_SCRIPT
                    base[src/"src/menu.c"]=lambda s:new_campaign_fx.save_menu(s,campaign_monomyth,campaign_unbound)
                    prev_import=base[RUNTIME_3]
                    base[RUNTIME_3]=lambda s:new_campaign_fx.runtime(prev_import(s),campaign_monomyth,campaign_unbound,bool(warehouse))
                if campaign_monomyth:
                    prev_clock=base[src/"src/overworld.c"]
                    base[src/"src/overworld.c"]=lambda s:new_campaign_fx.clock_patch(prev_clock(s))


            if whole_rocket:
                from xgba_whole_rocket_fixture import patch_room, patch_script
                map_path=src/"data/maps/LittlerootTown/map.json"
                script_path=src/"data/maps/LittlerootTown/scripts.inc"
                prior_map,prior_script=base.get(map_path,lambda s:s),base.get(script_path,lambda s:s)
                base[map_path]=lambda s:patch_room(prior_map(s))
                base[script_path]=lambda s:patch_script(prior_script(s))

            with replace_text(base):
                subprocess.run(["make","emerald","-j5"],cwd=src,check=True)
            return dict(rocket_layout=camp.layout_id,rocket_map=camp.map_number,goldenrod_layout=gold,goldenrod_map=number,sajadi=sajadi,route35=route,bryan=bryan,kim=kim,mixed=mixed,**({"campaigns":True,"pallet_layout":pallet[0],**({"campaign_starter":True} if campaign_starter else {}),**({"campaign_firered_starter":True} if campaign_firered_starter else {}),**({"campaign_johto_starter":True,"new_bark_layout":new_bark[0]} if campaign_johto_starter else {}),**({"campaign_map_art":True} if campaign_map_art else {}),**({"campaign_rocket_first":True} if campaign_rocket_first else {}),**({"campaign_wild_catch":True} if campaign_wild_catch else {}),**({"campaign_rocket_warehouse":warehouse[0]} if warehouse else {}),**({"warehouse_actors":True} if warehouse_actors_rom else {}),**({"athanto_chart":True} if athanto_chart else {}),**({"whole_rocket_hop":True} if whole_rocket else {}),**({"new_campaign_layouts":imports} if imports else {})} if campaigns else {}))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path)
    ap.add_argument("private_identity",type=Path)
    ap.add_argument("--sajadi",action="store_true")
    ap.add_argument("--route35",action="store_true")
    ap.add_argument("--bryan",action="store_true")
    ap.add_argument("--kim",action="store_true")
    ap.add_argument("--mixed",action="store_true")
    ap.add_argument("--campaigns",action="store_true")
    ap.add_argument("--campaign-starter",action="store_true")
    ap.add_argument("--campaign-firered-starter",action="store_true")
    ap.add_argument("--campaign-johto-starter",action="store_true")
    ap.add_argument("--campaign-map-art",action="store_true")
    ap.add_argument("--campaign-rocket-first",action="store_true")
    ap.add_argument("--campaign-wild-catch",action="store_true")
    ap.add_argument("--campaign-rocket-warehouse",action="store_true")
    ap.add_argument("--warehouse-actors-rom",type=Path)
    ap.add_argument("--campaign-full-rocket-hop",action="store_true")
    ap.add_argument("--campaign-athanto-chart",action="store_true")
    ap.add_argument("--campaign-monomyth",action="store_true")
    ap.add_argument("--campaign-unbound",action="store_true")
    args=ap.parse_args()
    if args.campaign_full_rocket_hop and (not args.campaign_map_art or args.campaign_rocket_first or args.campaign_monomyth or args.campaign_unbound):
        ap.error("--campaign-full-rocket-hop is its own native-front-end test variant")
    if args.campaign_athanto_chart and not args.campaign_monomyth:
        ap.error("--campaign-athanto-chart requires --campaign-monomyth")
    if (args.campaign_monomyth or args.campaign_unbound) and (not args.campaign_map_art or args.campaign_rocket_warehouse or args.campaign_wild_catch):
        ap.error("Additional donors need map art and their independent acceptance fixture")
    if args.warehouse_actors_rom and not args.campaign_rocket_warehouse:
        ap.error("--warehouse-actors-rom requires --campaign-rocket-warehouse")
    if args.campaign_rocket_warehouse and (not args.campaign_rocket_first or args.campaign_wild_catch):
        ap.error("--campaign-rocket-warehouse needs Rocket-first and is independent of wild capture")
    if args.campaign_wild_catch and not args.campaign_rocket_first:
        ap.error("--campaign-wild-catch requires --campaign-rocket-first")
    if args.campaign_rocket_first and not args.campaign_map_art:
        ap.error("--campaign-rocket-first requires --campaign-map-art")
    if args.campaign_map_art and not args.campaign_johto_starter:
        ap.error("--campaign-map-art requires --campaign-johto-starter")
    if args.campaign_johto_starter and not args.campaign_firered_starter:
        ap.error("--campaign-johto-starter requires --campaign-firered-starter")
    if args.campaign_firered_starter and not args.campaign_starter:
        ap.error("--campaign-firered-starter requires --campaign-starter")
    if args.campaign_starter and not args.campaigns:
        ap.error("--campaign-starter requires --campaigns")
    if args.bryan and not (args.route35 and args.sajadi):
        ap.error("--bryan uses the same trainer table as Sajadi and requires Route 35")
    if args.kim and not args.bryan:
        ap.error("--kim requires --bryan to test same-map trainers")
    if args.mixed and not args.kim:
        ap.error("--mixed expects the Kim route fixture")
    args.private_identity.write_text(json.dumps(build(args.source.resolve(),args.sajadi,args.route35,args.bryan,args.kim,args.mixed,args.campaigns,args.campaign_starter,args.campaign_firered_starter,args.campaign_johto_starter,args.campaign_map_art,args.campaign_rocket_first,args.campaign_wild_catch,args.campaign_rocket_warehouse,args.campaign_monomyth,args.campaign_unbound,args.warehouse_actors_rom,args.campaign_athanto_chart,args.campaign_full_rocket_hop),indent=2)+"\n")
