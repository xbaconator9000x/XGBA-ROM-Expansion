#!/usr/bin/env python3
"""Build an opt-in two-opponent mixed battle pack from pinned private donors."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from xgba_expansion_source_adapter import _one
from xgba_hns_kim_preflight import save as save_kim
from xgba_hns_trainer_gate import TRAINER_RECORD, TRAINER_TABLE, MON_RECORD
from xgba_hns_goldenrod_preflight import SOURCE
from xgba_tre_scene_preflight import SOURCE_HASH, BinaryMapDiscovery
from xgba_tre_sajadi_preflight import verified_roster

GBA_ROM = 0x08000000
STOCK_HASH = {"firered":"3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac",
              "hoenn":"a9dec84dfe7f62ab2220bafaef7479da0929d066ece16a6885f6226db19085af"}
FRONT_AND_PALETTE = {
    "firered": (0x2350AC, 0x23730C, 219, 2048),
    "hoenn": (0x30A18C, 0x303678, 73, 4096),
}
ROM_SIZE_STOCK = 16 << 20
PREFIX = "hns.route35.kim."
# Verified against FireRed's independently named Grass tileset, map and palette.
ARENA = ((0x24844C,3136),(0x2489A8,4096),(0x248400,96))
PAGE_DIGESTS = {
    "text.00":"d8a8feba2a4ef3ae3e3fa68b89687bedfe6ad64bf97bb04a6f4097b8ceb962f6",
    "portrait.00":"c33b745068c58df4f9bf0a23049661b27a2934ac006503793feb1594309d8d3a",
    "party.00":"064217bc19661fcc6e2a585b33edfa27bd4d23d09c754957da8f6c7b38538bdd",
    "party.01":"6b18c96b1842cba541d1293755442692e2b4649d1900fc577baddc1dc6026208",
    "front.00":"30ff7869d75d4436d64842a9ffa8a971ea772de3f981ffc6cafcceeb4fd75699",
    "front.01":"ad13ccd179aa682e35b47179d4866af1c4c30544d99e622c5a67c69879292ab6",
    "arena.00":"e063f1624bb3febf6787f63f209cfdeede6f29b8c8cc8788d1c341735b567b37",
    "arena.01":"52313ec6a4ff47ff805c69a4cbd05a5fd38dc4459998f84c5d10a045e0daf451",
    "arena.02":"e8d82a94709e05473c9b303eccd5cedbe0dda3e2ef501573208a7c7b41d36c5f",
}

DOUBLE_DIGESTS = {"party.02":"c316a3496d1bd0cbeee94260db36ecea537d86e4779c7822a9a3bf2b8a26e30b",
                  "front.02":"6da61004d34693abde3f6878524dc1a38ff72b5c82cf855b0e003776fec5df79"}


# ROM revision, back & palette tables, national species ID, SHA-256 of tiles+palette.
PLAYER_BACK = (
    ("firered", 0x23654C, 0x23730C, 384, "96458818bda54df2b8a852c2cc1611c1d92a213d53e610dedf6467a8048aca68"),
    ("hoenn", 0x3028B8, 0x303678, 381, "b4ec10b7603c0aba6975c1acadcd53afef8aed7a2d84e942135678d4e4d18422"),
    ("hoenn", 0x3028B8, 0x303678, 282, "e64d3c6b1d6428b35188f973339cd63302507af6cd4bac4f641cf7faa8b449a0"),
)

def player_back_page(data, index):
    donor, table, palettes, species, digest = PLAYER_BACK[index]
    blob=data[donor]
    verify_stock(donor, blob)
    pix,length,tag=struct.unpack_from("<IHH",blob,table+species*8)
    pal,ptag,pad=struct.unpack_from("<IHH",blob,palettes+species*8)
    if (length,tag,ptag,pad)!=(2048,species,species,0):
        raise ValueError("Back descriptor does not match pinned donor")
    page=gba_lz(blob,pix-GBA_ROM,2048)+gba_lz(blob,pal-GBA_ROM,32)
    require_hash(page,digest)
    return page


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require_hash(data, expected):
    if sha(data) != expected:
        raise ValueError("Different donor revision")


def gba_lz(data, offset, expected):
    if offset < 0 or offset + 4 > len(data) or expected <= 0 or expected > 16384:
        raise ValueError("Invalid LZ resource bounds")
    if data[offset] != 0x10 or int.from_bytes(data[offset+1:offset+4], "little") != expected:
        raise ValueError("Unexpected LZ header or output length")
    i, out = offset + 4, bytearray()
    while len(out) < expected:
        if i == len(data): raise ValueError("Truncated LZ flags")
        flags = data[i]; i += 1
        for bit in range(7, -1, -1):
            if len(out) == expected: break
            if i == len(data): raise ValueError("Truncated LZ data")
            if not flags & 1 << bit:
                out.append(data[i]); i += 1
                continue
            if i + 2 > len(data): raise ValueError("Truncated LZ pair")
            count = (data[i] >> 4) + 3
            back = ((data[i] & 15) << 8 | data[i+1]) + 1
            i += 2
            if back > len(out) or len(out) + count > expected:
                raise ValueError("LZ pair outside exact output")
            for _ in range(count): out.append(out[-back])
    return bytes(out)


def verify_stock(donor, data):
    require_hash(data, STOCK_HASH[donor])
    if len(data)!=ROM_SIZE_STOCK:
        raise ValueError("Wrong stock image size")


def front(data, donor, alternate=None):
    front_table, palette_table, species, actual_size = FRONT_AND_PALETTE[donor]
    if alternate is not None:
        if donor!="firered" or alternate!=110: raise ValueError("Unverified alternate sprite")
        species=alternate
    pix,size,tag=struct.unpack_from("<IHH",data,front_table+8*species)
    pal, paltag, pad=struct.unpack_from("<IHH",data,palette_table+8*species)
    if (size,tag,paltag,pad)!=(2048,species,species,0):
        raise ValueError("Unexpected image or palette descriptor")
    art=gba_lz(data,pix-GBA_ROM,actual_size)
    colours=gba_lz(data,pal-GBA_ROM,32)
    if not any(art) or any(v[0]&0x8000 for v in struct.iter_unpack("<H",colours)):
        raise ValueError("Expected nonempty tiles and RGB555 palette")
    return art+colours


def stock_front(rom, decoder):
    """Decode exact engine-linked fallback art, not the external donor."""
    symbols=subprocess.check_output(["arm-none-eabi-nm","-S","-g",str(rom.with_suffix(".elf"))],
                                    text=True).splitlines()
    data=rom.read_bytes()
    def linked(name):
        addr,size,_,_=next(x.split() for x in symbols if x.endswith(" "+name))
        start=int(addr,16)-GBA_ROM
        length=int(size,16)
        if not 0<start<len(data) or length<1 or start+length>len(data):
            raise ValueError("Stock fallback symbol outside linked ROM")
        return data[start:start+length]
    with tempfile.TemporaryDirectory() as work:
        work=Path(work)
        coded,raw=work/"pic.smol",work/"pic.4bpp"
        coded.write_bytes(linked("gMonFrontPic_Tentacruel"))
        subprocess.run([str(decoder),"-d",str(coded),str(raw)], timeout=15,
                       check=True,capture_output=True)
        art=raw.read_bytes()
    palette=linked("gMonPalette_Tentacruel")
    if len(art)!=4096 or len(palette)!=32:
        raise ValueError("Expected linked native 2-frame front and palette")
    combined=art+palette
    if sha(combined)==PAGE_DIGESTS["front.01"]:
        raise ValueError("Selected fallback art must actually differ from donor art")
    return combined


def stock_gardevoir_back(rom, decoder):
    """Decode the second path's native linked stock fallback independently of donor pack."""
    symbols=subprocess.check_output(["arm-none-eabi-nm","-S","-g",str(rom.with_suffix(".elf"))],
                                    text=True).splitlines()
    blob=rom.read_bytes()
    def linked(name):
        addr,size,_,_=next(x.split() for x in symbols if x.endswith(" "+name))
        start=int(addr,16)-GBA_ROM
        length=int(size,16)
        if not 0<start<len(blob) or length<1 or start+length>len(blob):
            raise ValueError("Stock fallback symbol outside linked ROM")
        return blob[start:start+length]
    with tempfile.TemporaryDirectory() as work:
        coded,raw=Path(work)/"back.smol",Path(work)/"back.4bpp"
        coded.write_bytes(linked("gMonBackPic_Gardevoir"))
        subprocess.run([str(decoder),"-d",str(coded),str(raw)], timeout=15,check=True,capture_output=True)
        art=raw.read_bytes()
    pal=linked("gMonPalette_Gardevoir")
    if len(art)!=2048 or len(pal)!=32 or sha(art+pal)==PLAYER_BACK[2][-1]:
        raise ValueError("Native fallback must have distinct exact rear tiles/palette")
    return art+pal


def validate_compound_manifest(manifest):
    expected={"party.00":36,"party.01":36,"front.00":2080,"front.01":4128,"text.00":256,"portrait.00":2080, **{f"arena.0{i}":n for i,(_,n) in enumerate(ARENA)}}
    double=manifest.get("compound",{}).get("double",False)
    if double:
        expected.update({"party.02":36,"front.02":2080})
    backs=manifest.get("compound",{}).get("player_back",False)
    hashes=dict(PAGE_DIGESTS,**DOUBLE_DIGESTS) if double else dict(PAGE_DIGESTS)
    if backs:
        if not double: raise ValueError("Player backs require doubles")
        expected.update({f"back.0{i}":2080 for i in range(len(PLAYER_BACK))})
        hashes.update({f"back.0{i}":p[-1] for i,p in enumerate(PLAYER_BACK)})
    rows=manifest["pages"]
    if manifest.get("compound",{}).get("schema")!=1 or len(rows)!=len(expected) or {
        r["id"].removeprefix(PREFIX):r["length"] for r in rows if r["id"].startswith(PREFIX)
    }!=expected:
        raise ValueError("Unexpected native compound asset set")
    if manifest["compound"].get("donors") != dict(STOCK_HASH,**{
        "rocket":SOURCE_HASH,"heart-soul":SOURCE.rom_sha256}):
        raise ValueError("Unpinned compound donor identity")
    if {r["id"].removeprefix(PREFIX):r.get("sha256") for r in rows} != hashes:
        raise ValueError("Compound page did not match its pinned donor bytes")


def save(out,hns,rocket,fire,emerald,decoder,double=False,player_back=False):
    if player_back and not double:
        raise ValueError("Player backs require doubles")
    data = {k: p.read_bytes() for k,p in (("heart-soul",hns),("rocket",rocket),("firered",fire),("hoenn",emerald))}
    require_hash(data["heart-soul"], SOURCE.rom_sha256)
    require_hash(data["rocket"], SOURCE_HASH)
    verify_stock("firered",data["firered"])
    verify_stock("hoenn",data["hoenn"])
    original = data["heart-soul"]
    address,=struct.unpack_from("<I",original,TRAINER_TABLE + TRAINER_RECORD*321 + 36)
    at=address-GBA_ROM
    if not 0<=at<=len(original)-MON_RECORD: raise ValueError("Out-of-range H&S party")
    tent=original[at:at+MON_RECORD]
    if len(tent)!=36 or struct.unpack_from("<H",tent,20)[0]!=73 or tent[26]!=57:
        raise ValueError("Unexpected H&S Tentacruel record")
    materials=[("party.01",tent),("front.00",front(data["firered"],"firered")),("front.01",front(data["hoenn"],"hoenn"))]
    materials+= [(f"arena.0{i}",gba_lz(data["firered"],a,n)) for i,(a,n) in enumerate(ARENA)]
    if any((w & 1023)>=98 or w>>12 not in (0,2,3) for w, in struct.iter_unpack("<H",materials[-2][1])):
        raise ValueError("Arena screenblock no longer fits supported BG3 tile/palette region")
    if double:
        weezing=verified_roster(BinaryMapDiscovery(rocket))[72:108]
        materials.extend([("party.02",weezing),("front.02",front(data["firered"],"firered",110))])
    if player_back:
        materials.extend((f"back.0{i}",player_back_page(data,i)) for i in range(len(PLAYER_BACK)))
    save_kim(hns,decoder.resolve(),out,rocket)
    path=out/"private-manifest.json"
    manifest=json.loads(path.read_text())
    for label,material in materials:
        name=label+".bin"
        (out/name).write_bytes(material)
        manifest["pages"].append(dict(id=PREFIX+label,file=name,length=len(material),sha256=sha(material)))
    manifest["compound"]={"schema":1,"donors":{k:sha(v) for k,v in data.items()},
      "roster":[{"source":"rocket","species":219,"level":73,"art":"firered","move":"Emerald Protect"},
                {"source":"heart-soul","species":73,"level":57,"art":"hoenn","move":"Emerald Detect"}],
      "arena":"FireRed Grass, three authenticated BG3 pages","animation":"Emerald engine stock"}
    if double:
        manifest["compound"]["double"]=True
        manifest["compound"]["roster"].insert(1,{"source":"rocket","species":110,
                    "level":73,"art":"firered","move":"Emerald Splash"})
    if player_back:
        manifest["compound"]["player_back"]=True
    validate_compound_manifest(manifest)
    path.write_text(json.dumps(manifest,indent=2)+"\n")


def battle_graphics(text, player_back=False):
    marker="void BattleLoadMonSpriteGfx(struct Pokemon *mon, enum BattlerId battler)"
    start=text.index(marker)
    stop=text.index("\n}",start)+2
    prefix,tail=text[:start],text[start:stop]
    anchor="    XgbaExpansionMonAttempt(!IsOnPlayerSide(battler), species);"
    tail=_one(tail,anchor,"""    u16 nativeDonorPalette[16];
    const bool8 nativeDonorLoaded = !IsOnPlayerSide(battler) && !isShiny &&
        gBattleSpritesDataPtr->battlerData[battler].transformSpecies==SPECIES_NONE &&
        XgbaCompoundKimFront(species, gMonSpritesGfxPtr->spritesGfx[position], nativeDonorPalette);
""" + anchor,"Authenticated front art loader")
    tail=_one(tail,"    if (!XgbaExpansionTryMonPic(!IsOnPlayerSide(battler),",
              "    if (!nativeDonorLoaded && !XgbaExpansionTryMonPic(!IsOnPlayerSide(battler),",
              "Preserve stock fallback for unbound front art")
    tail=_one(tail,"    LoadPalette(paletteData, paletteOffset, PLTT_SIZE_4BPP);","    if (nativeDonorLoaded) paletteData=nativeDonorPalette;\n    LoadPalette(paletteData, paletteOffset, PLTT_SIZE_4BPP);","Exact front palette")
    if player_back:
        tail=_one(tail, "const bool8 nativeDonorLoaded = !IsOnPlayerSide(battler) && !isShiny &&",
            "const bool8 nativeDonorLoaded = !isShiny &&", "Enable guarded player back donor")
        tail=_one(tail, "XgbaCompoundKimFront(species, gMonSpritesGfxPtr->spritesGfx[position], nativeDonorPalette);",
            "(IsOnPlayerSide(battler) ? (!illusionMon && XgbaCompoundKimBack(species, gMonSpritesGfxPtr->spritesGfx[position], nativeDonorPalette))\n"
            "                                : XgbaCompoundKimFront(species, gMonSpritesGfxPtr->spritesGfx[position], nativeDonorPalette));",
            "Dispatch to separately authenticated back art")
        prefix+="extern bool8 XgbaCompoundKimBack(u32 species, void *dest, u16 *palette);\n"
    return prefix+"extern bool8 XgbaCompoundKimFront(u32 species, void *dest, u16 *palette);\n"+tail+text[stop:]


def battle_background(text):
    import re
    text=_one(text,"static void LoadBattleEnvironmentGfx(u16 environment)",
              "extern bool8 XgbaCompoundKimArena(u8 part);\nstatic void LoadBattleEnvironmentGfx(u16 environment)",
              "Compound arena hook declaration")
    start=text.index("static void LoadBattleEnvironmentGfx(u16 environment)")
    stop=text.index("// Loads the entry",start)
    direct=text[start:stop]
    steps=[r"DecompressDataWithHeaderVram\(gBattleEnvironmentInfo.*background\.tileset.*",r"DecompressDataWithHeaderVram\(gBattleEnvironmentInfo.*background\.tilemap.*",
           r"LoadPalette\(gBattleEnvironmentInfo.*BG_PLTT_ID\(2\), 3 \* PLTT_SIZE_4BPP\);"]
    for i,step in enumerate(steps):
        direct,count=re.subn(r"(?m)^    ("+step+r")",rf"    if (!XgbaCompoundKimArena({i})) \1",direct)
        if count!=1: raise ValueError("Unexpected native direct battle BG loader")
    text=text[:start]+direct+text[stop:]
    start=text.index("bool8 LoadChosenBattleElement(u8 caseId)")
    first, tail=text[:start],text[start:]
    for i,step in enumerate(steps):
        tail,count=re.subn(r"(?m)^        ("+step+r")",rf"        if (!XgbaCompoundKimArena({i})) \1",tail,count=1)
        if count!=1: raise ValueError("Unexpected native staged battle BG loader")
    return first+tail


RESHOW_INPUT_SHA256="c5cc9ec7e3899e45c586e97b26c0c7a6554ee57fba2737c33d67525969044dc6"

def reshow_scratch_first(text):
    if sha(text.encode("utf-8"))!=RESHOW_INPUT_SHA256:
        raise ValueError("Upstream reshow_battle_screen.c differs from the pinned verified input")
    before="""        ScanlineEffect_Clear();
        BattleInitBgsAndWindows();
        AllocateBattleGfxResources();
        SetBgAttribute"""
    after="""        ScanlineEffect_Clear();
        if (gBattleTypeFlags & BATTLE_TYPE_ARENA)
        {
            // Keep the original Arena order until its special BG bindings are tested.
            BattleInitBgsAndWindows();
            AllocateBattleGfxResources();
        }
        else
        {
            // Restore startup's first-fit order: consume the old scratch pocket first.
            AllocateBattleGfxResources();
            BattleInitBgsAndWindows();
        }
        SetBgAttribute"""
    return _one(text,before,after,"Pinned ordinary re-show scratch/window order")

LINK_BUFFERS_INPUT_SHA256="55047b85c8129a9ff9a2aa7fc6ebce8b2b6fdc72d357f71d709395295915f02f"

def omit_offline_fixture_link_buffers(text):
    if sha(text.encode("utf-8"))!=LINK_BUFFERS_INPUT_SHA256:
        raise ValueError("Upstream battle_util2.c differs from the pinned verified input")
    text=_one(text,'#include "window.h"','#include "window.h"\n#include "battle_setup.h"\n#include "link.h"\n#include "constants/opponents.h"',
              "Exact fixture-only identity and communication guards")
    before="""    gLinkBattleSendBuffer = AllocZeroed(BATTLE_BUFFER_LINK_SIZE);
    gLinkBattleRecvBuffer = AllocZeroed(BATTLE_BUFFER_LINK_SIZE);"""
    after="""    // Probe only the exact ordinary local Kim double; preserve allocations for every other mode.
    const u32 testFlags = BATTLE_TYPE_DOUBLE | BATTLE_TYPE_TRAINER;
    if ((gBattleTypeFlags & ~BATTLE_TYPE_IS_MASTER) == testFlags && TRAINER_BATTLE_PARAM.opponentA == TRAINER_XGBA_KIM
        && !gReceivedRemoteLinkPlayers && !gWirelessCommType)
    {
        gLinkBattleSendBuffer = NULL;
        gLinkBattleRecvBuffer = NULL;
    }
    else
    {
        gLinkBattleSendBuffer = AllocZeroed(BATTLE_BUFFER_LINK_SIZE);
        gLinkBattleRecvBuffer = AllocZeroed(BATTLE_BUFFER_LINK_SIZE);
    }"""
    return _one(text,before,after,"Exact local fixture without Link queues")


def patch_compound_sources(src,base,double=False,player_back=False,reshow_first=False,offline_queues=False):
    p=src/"src/data.c"
    original=base[p]
    def two_party(text):
        data=_one(original(text),"struct TrainerMon gXgbaMixedKimParty = {0};",
                 "struct TrainerMon gXgbaMixedKimParty[%d] = {0};"%(3 if double else 2),"Bounded mutable mixed team")
        data=_one(data,".party = &gXgbaMixedKimParty,",".party = gXgbaMixedKimParty,","Mixed team pointer")
        loc=data.index("[DIFFICULTY_NORMAL][TRAINER_XGBA_KIM] =")
        tail=data[loc:].replace(".partySize = 1,",f".partySize = {3 if double else 2},",1)
        if double:
            tail=tail.replace("TRAINER_BATTLE_TYPE_SINGLES","TRAINER_BATTLE_TYPE_DOUBLES",1)
        return data[:loc]+tail
    base[p]=two_party
    p=src/"src/battle_gfx_sfx_util.c"
    original_graphics=base[p]
    base[p]=lambda text:battle_graphics(original_graphics(text),player_back=player_back)
    base[src/"src/battle_bg.c"]=battle_background
    if reshow_first:
        if not (double and player_back):
            raise ValueError("Re-show order is opt-in for the pinned player-back doubles fixture")
        base[src/"src/reshow_battle_screen.c"]=reshow_scratch_first
    if offline_queues:
        if not (double and player_back and reshow_first):
            raise ValueError("Offline queue omission requires the verified reordered player-back fixture")
        base[src/"src/battle_util2.c"]=omit_offline_fixture_link_buffers


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("out","hns","rocket","fire","emerald","decoder"): ap.add_argument(name,type=Path)
    ap.add_argument("--double",action="store_true")
    ap.add_argument("--player-back",action="store_true")
    args=ap.parse_args()
    save(**vars(args))
