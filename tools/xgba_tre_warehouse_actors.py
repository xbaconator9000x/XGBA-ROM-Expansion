"""Exact first-control actor subset from the hash-pinned donor, no donor bytes in Git."""
import struct
from xgba_tre_scene_preflight import BinaryMapDiscovery, SOURCE_HASH, DONOR_GFX_TABLE, checked

# Order is shared with native loader; the first is the verified player 0x16d.
ROLES=((0x16D,0x5C2BB4,9),(0xFE,0x5C2C7C,3),(0x1CF,0x5C2BD4,3),
       (0x176,0x5C2BD4,3),(0x1D0,0x5C2CD4,3))
# All first-control live slots in original mGBA. Farther actors don't spawn there.
VISIBLE={1,2,3,4,5,6,7,8,10,12,13,17,22,23,24}

def read(rom_path):
    from xgba_tre_scene_preflight import MAP_TABLE
    rom=BinaryMapDiscovery(rom_path)
    if rom.digest!=SOURCE_HASH: raise ValueError("Expected exact Rocket English 3.06")
    maps=rom._candidate(MAP_TABLE,0,allow_null_slots=True)["maps"]
    m,=(q for q in maps if (q["group"],q["map"])==(34,58))
    if m["object_count"]!=24: raise ValueError("Warehouse actor count drift")
    objects=checked(rom,m["event_array_offsets"][0],24*24)
    def offset(p,n):
        at=rom.pointer(p,n)
        if at is None: raise ValueError("Warehouse actor pointer out of range")
        return at
    art=bytearray()
    for gfx,palette_rec,frames in ROLES:
        info=offset(struct.unpack("<I",checked(rom,DONOR_GFX_TABLE+4*gfx,4))[0],36)
        _,tag,_,_,w,h=struct.unpack("<6H",checked(rom,info,12))
        pal,pal_tag=struct.unpack("<IH",checked(rom,palette_rec,6))
        if (w,h,tag)!=(16,32,pal_tag):raise ValueError("Warehouse descriptor drift")
        ptr=offset(struct.unpack("<I",checked(rom,info+28,4))[0],frames*8)
        for p,n in struct.iter_unpack("<II",checked(rom,ptr,frames*8)):
            if n!=256:raise ValueError("Warehouse image extent drift")
            art.extend(checked(rom,offset(p,256),256))
        art.extend(checked(rom,offset(pal,32),32))
    roster=[]
    for i in range(24):
        row=objects[i*24:(i+1)*24]; local=row[0]
        if local not in VISIBLE:continue
        x,y,elevation,move=struct.unpack_from("<hhBB",row,4)
        role=next(j for j,(gfx,_,_) in enumerate(ROLES) if gfx==struct.unpack_from("<H",row,1)[0])
        if elevation!=3 or move not in (0,7):raise ValueError("Warehouse standing actor drift")
        roster.append(dict(local_id=f"LOCALID_RECRUIT_{local}",graphics_id=f"0x{0x0f10+role:X}",x=x,y=y,elevation=elevation,
            movement_type="MOVEMENT_TYPE_FACE_UP" if move==7 else "MOVEMENT_TYPE_FACE_DOWN",
            movement_range_x=0,movement_range_y=0,trainer_type="TRAINER_TYPE_NONE",
            trainer_sight_or_berry_tree_id="0",script="XgbaRocketWarehouse_ActorNoOp",flag="0"))
    if len(art)!=5536 or len(roster)!=15:raise ValueError("Warehouse first-control packing mismatch")
    return bytes(art),roster
