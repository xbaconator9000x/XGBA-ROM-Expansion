#!/usr/bin/env python3
"""Build an opt-in Goldenrod + Burned Tower play route without ROM donor bytes."""
from __future__ import annotations
from contextlib import contextmanager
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
from xgba_tre_room_port import patched_field_camera
from xgba_tre_emerald_fixture import (tre_config, replace_text, patch_field_data,
                                     patch_menu, CLAIM_FLAG, RUNTIME)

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


def overworld(original):
    s=rocket.rocket_observers(rocket.fly_prerequisites(original),"emerald")
    s=_one(s, "    if (!IS_FRLG)\n        ScriptGiveMon(SPECIES_TAILLOW, 5, ITEM_NONE);",
       '    StringCopy(gSaveBlock2Ptr->playerName, COMPOUND_STRING("PLAYER"));\n'
       '    if (!IS_FRLG)\n        ScriptGiveMon(SPECIES_TAILLOW, 5, ITEM_NONE);',
       "Initialize name placeholder in synthetic new-game setup only")
    s=_one(s,"static void XgbaRocketObserveField(void)\n{",
      "extern void XgbaThreeWorldObserveParty(void);\n"
      "static void XgbaRocketObserveField(void)\n{\n    XgbaThreeWorldObserveParty();",
      "Record the actual gameplay party across the three worlds")
    return s.replace(f"FlagGet({rocket.FLAG})",f"FlagGet({CLAIM_FLAG})")

def build(src, sajadi=False, route35=False, bryan=False, kim=False, mixed=False, compound=False, double=False, player_back=False, reshow_first=False, offline_queues=False):
    if player_back and not (compound and double):
        raise ValueError("Player back proof requires the native compound doubles fixture")
    if reshow_first and not player_back:
        raise ValueError("Re-show order requires native compound doubles with player backs")
    if offline_queues and not (reshow_first and player_back and compound and double):
        raise ValueError("Offline queue omission requires the verified reordered player-back fixture")
    with patched_source(src,"emerald",overworld_play=True,fly_ui_witness=True), tre_config():
        with rocket.overlay(src,"emerald") as camp, goldenrod_shell(src,camp) as (gold,number), route35_fx.shells(src,camp,route35,bryan,kim,mixed) as route:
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
                    + ("#define XGBA_COMPOUND_KIM\n" if compound else "")
                    + ("#define XGBA_DOUBLE_KIM\n" if double else "")
                    + ("#define XGBA_COMPOUND_PLAYER_BACK\n" if player_back else "")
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
            if compound:
                from xgba_compound_battle import patch_compound_sources
                patch_compound_sources(src, base, double=double, player_back=player_back,reshow_first=reshow_first,offline_queues=offline_queues)
            if bryan:
                previous_overworld=base[src/"src/overworld.c"]
                base[src/"src/overworld.c"]=lambda s,previous=previous_overworld:previous(s).replace("MOVE_PSYCHIC, 0","MOVE_POWER_GEM, 0")
            if route35:
                previous=base[RUNTIME_3]
                base[RUNTIME_3]=lambda s:"#define XGBA_ROUTE35_FIXTURE\n"+previous(s)
            if double:
                previous_overworld=base[src/"src/overworld.c"]
                base[src/"src/overworld.c"]=lambda s,previous=previous_overworld:_one(previous(s),
                     "        SetMonMoveSlot(&gPlayerParty[0], MOVE_FLY, 1);",
                     """        SetMonMoveSlot(&gPlayerParty[0], MOVE_FLY, 1);
        ScriptGiveMon(SPECIES_LATIOS, 100, ITEM_CHOICE_SPECS);
        SetMonMoveSlot(&gPlayerParty[1], MOVE_PROTECT, 0);
""","Opt-in double challenge's second participant")
            if player_back:
                previous_overworld=base[src/"src/overworld.c"]
                base[src/"src/overworld.c"]=lambda s,previous=previous_overworld:_one(previous(s).replace("MOVE_POWER_GEM, 0", "MOVE_PSYSTRIKE, 0"),
                    "        SetMonMoveSlot(&gPlayerParty[1], MOVE_PROTECT, 0);",
                    "        SetMonMoveSlot(&gPlayerParty[1], MOVE_PROTECT, 0);\n"
                    "        ScriptGiveMon(SPECIES_GARDEVOIR, 100, ITEM_CHOICE_SPECS);\n"
                    "        SetMonMoveSlot(&gPlayerParty[2], MOVE_MOONBLAST, 0);",
                    "Opt-in native party menu reserve")
            with replace_text(base):
                subprocess.run(["make","emerald","-j5"],cwd=src,check=True)
            return dict(rocket_layout=camp.layout_id,rocket_map=camp.map_number,goldenrod_layout=gold,goldenrod_map=number,sajadi=sajadi,route35=route,bryan=bryan,kim=kim,mixed=mixed,compound=compound,double=double,player_back=player_back,**({"reshow_first":True} if reshow_first else {}),**({"offline_queues":True} if offline_queues else {}))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path)
    ap.add_argument("private_identity",type=Path)
    ap.add_argument("--sajadi",action="store_true")
    ap.add_argument("--route35",action="store_true")
    ap.add_argument("--bryan",action="store_true")
    ap.add_argument("--kim",action="store_true")
    ap.add_argument("--mixed",action="store_true")
    ap.add_argument("--compound",action="store_true")
    ap.add_argument("--compound-double",action="store_true")
    ap.add_argument("--player-back",action="store_true")
    ap.add_argument("--reshow-scratch-first",action="store_true")
    ap.add_argument("--omit-offline-fixture-link-queues",action="store_true")
    args=ap.parse_args()
    if args.bryan and not (args.route35 and args.sajadi):
        ap.error("--bryan uses the same trainer table as Sajadi and requires Route 35")
    if args.kim and not args.bryan:
        ap.error("--kim requires --bryan to test same-map trainers")
    if args.mixed and not args.kim:
        ap.error("--mixed expects the Kim route fixture")
    if args.compound and not args.mixed:
        ap.error("--compound requires --mixed")
    if args.compound_double and not args.compound:
        ap.error("--compound-double requires --compound")
    if args.player_back and not args.compound_double:
        ap.error("--player-back requires --compound-double")
    if args.reshow_scratch_first and not args.player_back:
        ap.error("--reshow-scratch-first requires --player-back")
    if args.omit_offline_fixture_link_queues and not args.reshow_scratch_first:
        ap.error("Offline queue omission requires --reshow-scratch-first")
    args.private_identity.write_text(json.dumps(build(args.source.resolve(),args.sajadi,args.route35,args.bryan,args.kim,args.mixed,args.compound,args.compound_double,args.player_back,args.reshow_scratch_first,args.omit_offline_fixture_link_queues),indent=2)+"\n")
