"""Extract reviewed TM/HM and local-item mappings directly from pinned source.

Read tracked source via git show, never build outputs or user ROMs. Regenerate
the checked-in facts and fingerprints; --check compares byte-for-byte.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from xgba_tardis_machine_bag import PROFILE_PATH, MEDICINE, BALLS, BERRIES, ORDINARY, REPELS

PINS = {
    "firered": "ce6406d8c2eaf46d543c8a2606de0c3cb1951982",
    "johto": "167aa6d537b109bb229c231ddce4616974c4da71",
    "hoenn": "79dd436920845ebc145577649de624f65298c209",
}


def extract(name, root):
    pin = PINS[name]
    actual = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if pin != actual:
        raise ValueError(f"Unreviewed {name} source HEAD")
    fingerprints = {}

    def source(path):
        b = subprocess.check_output(["git", "-C", str(root), "show", f"{pin}:{path}"])
        fingerprints[path] = hashlib.sha256(b).hexdigest()
        return b.decode()

    constants = source("include/constants/items.h")
    if name == "firered":
        ids = {k: int(v) for k, v in re.findall(r"^#define (ITEM_\w+) (\d+)\s*$", constants, re.M)}
        party = source("src/data/party_menu.h")
        table = re.search(r"static const u16 sTMHMMoves\[\] =\s*\{([^}]+)\}", party)[1]
        moves = re.findall(r"\bMOVE_([A-Z0-9_]+)", table)
        n_tm = int(re.search(r"#define NUM_TECHNICAL_MACHINES\s+(\d+)", constants)[1])
        n_hm = int(re.search(r"#define NUM_HIDDEN_MACHINES\s+(\d+)", constants)[1])
        if len(moves) != n_tm + n_hm:
            raise ValueError("FireRed machine table count differs")
        tm, hm = moves[:n_tm], moves[n_tm:]
        raw = json.loads(source("src/data/items.json"))["items"]
        items = {item["itemId"]: item for item in raw}
        party_code = source("src/party_menu.c")
        if "u16 tmNumber = item - ITEM_TM01_FOCUS_PUNCH;" not in party_code or "return sTMHMMoves[tmNumber];" not in party_code:
            raise ValueError("FireRed TM native move lookup differs")
        if "if (gSpecialVar_ItemId < ITEM_HM01)\n            RemoveBagItem(gSpecialVar_ItemId, 1);" not in party_code:
            raise ValueError("FireRed TM consumption behavior differs")
        def fr_machine(kind, move, i):
            item = f"ITEM_{kind}{i:02}"
            row = items[item]
            if row["pocket"] != "POCKET_TM_CASE" or row["importance"] != int(kind == "HM"):
                raise ValueError("FireRed machine item policy differs")
            # Cross-check independent table and the item's declared move.
            if re.sub(r"[^A-Z0-9]", "", move) != re.sub(r"[^A-Z0-9]", "", row["moveId"].upper()):
                raise ValueError("FireRed item move differs from machine table")
            return (ids[item], f"{kind.lower()}:{move}", "single-use" if kind == "TM" else "reusable", kind == "HM")
        rules = [fr_machine(kind, move, i) for kind, seq in (("TM", tm), ("HM", hm)) for i, move in enumerate(seq, 1)]
        # Only literal, numerically declared IDs, classified by actual native pocket.
        for k, row in items.items():
            if k in ids and row.get("pocket") == "POCKET_KEY_ITEMS":
                rules.append((ids[k], f"key:{k[5:]}", "local", True))
        for item in sorted(MEDICINE|BALLS|BERRIES|ORDINARY):
            row=items["ITEM_"+item]
            pocket="POCKET_BERRY_POUCH" if item in BERRIES else "POCKET_POKE_BALLS" if item in BALLS else "POCKET_ITEMS"
            if row["pocket"]!=pocket or row["importance"]!=0:
                raise ValueError(f"Unreviewed FireRed consumable pocket: {item}")
            if item in BALLS and row["battleUseFunc"]!="BattleUseFunc_PokeBallEtc":
                raise ValueError(f"Unreviewed FireRed ball: {item}")
            if item in BERRIES and (row["battleUsage"]!=1 or row["battleUseFunc"]!=("BattleUseFunc_Ether" if item=="LEPPA_BERRY" else "BattleUseFunc_Medicine")):
                raise ValueError(f"Unreviewed FireRed berry: {item}")
            if item in ORDINARY and (row["battleUsage"]!=0 or row["fieldUseFunc"]!=("FieldUseFunc_Repel" if item in REPELS else "FieldUseFunc_EvoItem")):
                raise ValueError(f"Unreviewed FireRed ordinary item: {item}")
        pouch=items["ITEM_BERRY_POUCH"]
        if ids["ITEM_BERRY_POUCH"]!=365 or pouch["pocket"]!="POCKET_KEY_ITEMS" or pouch["fieldUseFunc"]!="FieldUseFunc_BerryPouch":
            raise ValueError("FireRed Berry Pouch identity differs")
        item_code=source("src/item.c")
        flags=source("include/constants/flags.h")
        if "quantity + count <= 999" not in item_code:
            raise ValueError("FireRed native stack capacity differs")
        if not re.search(r"pocket == POCKET_BERRY_POUCH - 1[^{}]*\{[^}]*ITEM_BERRY_POUCH[^}]*FlagSet\(FLAG_SYS_GOT_BERRY_POUCH\)",item_code,re.S) or not re.search(r"^#define SYS_FLAGS .*// 0x800",flags,re.M) or not re.search(r"^#define FLAG_SYS_GOT_BERRY_POUCH\s+\(SYS_FLAGS \+ 0x47\)",flags,re.M):
            raise ValueError("FireRed Berry Pouch native acquisition differs")
    else:
        ids = {k: int(v) for k, v in re.findall(r"^\s*(ITEM_\w+)\s*=\s*(\d+),", constants, re.M)}
        if not re.search(r"\bITEM_CHERI_BERRY\s*=\s*FIRST_BERRY_INDEX\s*,",constants):
            raise ValueError("Expansion first berry alias differs")
        ids["ITEM_CHERI_BERRY"]=int(re.search(r"^\s*FIRST_BERRY_INDEX\s*=\s*(\d+),",constants,re.M)[1])
        if not re.search(r"^#define MAX_BAG_ITEM_CAPACITY\s+999\b",constants,re.M) or "min(MAX_BAG_ITEM_CAPACITY" not in source("src/item.c"):
            raise ValueError("Expansion native stack capacity differs")
        tm_header = source("include/constants/tms_hms.h")
        if name == "johto":
            tm_header = tm_header.split("#if IS_HNS", 1)[1].split("#else", 1)[0]
        def list_moves(kind):
            m = re.search(rf"^#define FOREACH_{kind}\(F\)\s*\\\n((?:\s+F\([A-Z0-9_]+\)(?:\s*\\)?\n?)+)", tm_header, re.M)
            if not m:
                raise ValueError("No native machine macro")
            return re.findall(r"F\(([A-Z0-9_]+)\)", m[1])
        tm, hm = list_moves("TM"), list_moves("HM")
        item_reader = source("include/item.h")
        if not all(v in item_reader for v in ("FOREACH_TM(UNPACK_ITEM_TO_TM_MOVE_ID)", "FOREACH_HM(UNPACK_ITEM_TO_HM_MOVE_ID)", "case CAT(ITEM_TM_, _tm): return CAT(MOVE_, _tm);", "case CAT(ITEM_HM_, _hm): return CAT(MOVE_, _hm);")):
            raise ValueError("Expansion TM native move lookup differs")
        if "RECURSIVELY(R_ZIP(ENUM_TM, TO_TMHM_NUMS NUMBERS_256, (FOREACH_TM(APPEND_COMMA))))" not in constants or "RECURSIVELY(R_ZIP(ENUM_HM, TO_TMHM_NUMS NUMBERS_256, (FOREACH_HM(APPEND_COMMA))))" not in constants:
            raise ValueError("Expansion native item alias generation differs")
        config = source("include/config/item.h")
        config_summary = source("include/config/summary_screen.h")
        if not re.search(r"^#define I_REUSABLE_TMS\s+FALSE\b", config, re.M) or not re.search(r"^#define P_ENABLE_ALL_TM_MOVES\s+FALSE\b", config_summary, re.M):
            raise ValueError("Expansion TM policy differs")
        code = source("src/party_menu.c")
        if "if (!GetItemImportance(item))\n            RemoveBagItem(item, 1);" not in code:
            raise ValueError("Expansion TM consumption behavior differs")
        data = source("src/data/items.h")
        entries = {}
        for m in re.finditer(r"^\s*\[(ITEM_\w+)\]\s*=\s*(?://[^\n]*\n\s*)?\{(.*?)^\s*\},", data, re.M | re.S):
            entries.setdefault(m[1], []).append(m[2])
        def expansion_machine(kind, move, i):
            item = f"ITEM_{kind}{i:02}"
            blocks = entries.get(f"ITEM_{kind}_{move}") or entries[item]
            expected = "I_REUSABLE_TMS" if kind == "TM" else "1"
            for body in blocks:
                if not re.search(rf"\.importance\s*=\s*{expected}\s*,", body) or not re.search(r"\.pocket\s*=\s*POCKET_TM_HM\s*,", body):
                    raise ValueError(f"Unreviewed machine item policy: {item}")
            return (ids[item], f"{kind.lower()}:{move}", "single-use" if kind == "TM" else "reusable", kind == "HM")
        rules = [expansion_machine(kind, move, i) for kind, seq in (("TM", tm), ("HM", hm)) for i, move in enumerate(seq, 1)]
        # Only literal numeric IDs whose every data variant is a key item.
        for k, blocks in entries.items():
            if k in ids and all(re.search(r"\.pocket\s*=\s*POCKET_KEY_ITEMS\s*,", v) for v in blocks):
                rules.append((ids[k], f"key:{k[5:]}", "local", True))
        expected_pocket = "POCKET_MEDICINE" if name == "johto" else "POCKET_ITEMS"
        for item in sorted(MEDICINE|BALLS|BERRIES|ORDINARY):
            pocket="POCKET_BERRIES" if item in BERRIES else "POCKET_POKE_BALLS" if item in BALLS else "POCKET_ITEMS" if item in ORDINARY else expected_pocket
            blocks=entries["ITEM_"+item]
            if not all(re.search(rf"\.pocket\s*=\s*{pocket}\s*,",v)
                       and not re.search(r"\.importance\s*=\s*1\s*,",v)
                       and (item not in BALLS or re.search(r"\.battleUsage\s*=\s*EFFECT_ITEM_THROW_BALL\s*,",v))
                       for v in blocks):
                raise ValueError(f"Unreviewed expansion consumable: {item}")
            if item in ORDINARY:
                handler="ItemUseOutOfBattle_Repel" if item in REPELS else "ItemUseOutOfBattle_EvolutionStone"
                if not all(re.search(rf"\.fieldUseFunc\s*=\s*{handler}\s*,",v) and not re.search(r"\.battleUsage\s*=",v) for v in blocks):
                    raise ValueError(f"Unreviewed expansion ordinary item: {item}")
            if item in BERRIES:
                effect="RESTORE_PP" if item=="LEPPA_BERRY" else "RESTORE_HP" if item in ("ORAN_BERRY","SITRUS_BERRY") else "CURE_STATUS"
                if not all(re.search(rf"\.battleUsage\s*=\s*EFFECT_ITEM_{effect}\s*,",v) for v in blocks):
                    raise ValueError(f"Unreviewed expansion berry: {item}")
    # Native pocket geometry, anchored to previously verified item/TM
    # offsets and checked against the pinned source struct and counts.
    bag_layout=source("include/global.h")
    limits=source("include/constants/global.h")
    def has_define(symbol,value):
        return re.search(r"^#define "+symbol+r"\s+"+re.escape(value)+r"(?:\s|$)",limits,re.M)
    if name=="firered":
        expected=(("BAG_ITEMS_COUNT","42"),("BAG_POKEBALLS_COUNT","13"),("BAG_TMHM_COUNT","58"),("BAG_BERRIES_COUNT","43"))
        for offset,member,count in (("0x0310","bagPocket_Items","BAG_ITEMS_COUNT"),("0x0430","bagPocket_PokeBalls","BAG_POKEBALLS_COUNT"),("0x0464","bagPocket_TMHM","BAG_TMHM_COUNT"),("0x054c","bagPocket_Berries","BAG_BERRIES_COUNT")):
            if f"/*{offset}*/ struct ItemSlot {member}[{count}];" not in bag_layout:
                raise ValueError("FireRed native pocket struct drift")
        if "/*0x0EE0*/ u8 flags[NUM_FLAG_BYTES];" not in bag_layout:
            raise ValueError("FireRed flags ABI differs")
        pockets={"items":[0x310,42],"balls":[0x430,13],"machines":[0x464,58],"berries":[0x54c,43]}
    else:
        fields=re.findall(r"struct ItemSlot (\w+)\[(BAG_\w+_COUNT)\];",bag_layout.split("struct Bag",1)[1].split("};",1)[0])
        filtered=[v for v,_ in fields if v not in ("treasures","battleItems")]
        if name=="johto":
            if not re.search(r"^#define I_COMBINE_BAG_POCKETS\s+TRUE",config,re.M) or filtered!=["items","keyItems","pokeBalls","TMsHMs","berries","medicine"]:
                raise ValueError("H&S combined native bag struct drift")
            expected=(("BAG_ITEMS_COUNT","(200 + 36)"),("BAG_KEYITEMS_COUNT","60"),("BAG_POKEBALLS_COUNT","39"),("BAG_TMHM_COUNT","160"),("BAG_BERRIES_COUNT","66"),("BAG_MEDICINE_COUNT","(60 + 32)"))
            # Native 0xaa0 TM base is independently witnessed; earlier/later
            # arrays are contiguous in this exact source.
            pockets={"items":[0xaa0+4*(160+66),92],"balls":[0xaa0-4*39,39],"machines":[0xaa0,160],"berries":[0xaa0+4*160,66],"ordinary":[0xaa0-4*(39+60+236),236]}
        else:
            if filtered!=["items","keyItems","pokeBalls","TMsHMs","berries"]:
                raise ValueError("EE native bag struct drift")
            expected=(("BAG_ITEMS_COUNT","30"),("BAG_KEYITEMS_COUNT","30"),("BAG_POKEBALLS_COUNT","16"),("BAG_TMHM_COUNT","64"),("BAG_BERRIES_COUNT","46"))
            pockets={"items":[0x560,30],"balls":[0x690-4*16,16],"machines":[0x690,64],"berries":[0x690+4*64,46]}
    if not all(has_define(k,v) for k,v in expected):
        raise ValueError("Pinned native bag counts differ")
    moves_header = source("include/constants/moves.h")
    if any(not re.search(r"\bMOVE_" + move + r"\b", moves_header) for move in tm + hm):
        raise ValueError("Undeclared native move symbol")
    rules.extend((ids["ITEM_"+item], "item:"+item, "single-use", False) for item in sorted(MEDICINE|BALLS|BERRIES|ORDINARY))
    # Alias or ambiguous numeric IDs fail closed. All known key IDs stay local.
    if len({r[0] for r in rules}) != len(rules):
        raise ValueError("Duplicate native item ID")
    return {"pin": pin, "fingerprints": fingerprints, "machine_counts": [len(tm), len(hm)], "native_pockets": pockets, "rules": sorted(rules)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in PINS:
        p.add_argument(key, type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    doc = {"schema": 1, "profiles": {name: extract(name, getattr(args, name)) for name in PINS}}
    data = json.dumps(doc, sort_keys=True, indent=2) + "\n"
    if args.check:
        if data != PROFILE_PATH.read_text():
            raise ValueError("Checked-in facts differ from reviewed source")
        print("PASS source-derived machine profiles", *(f"{k}={v['machine_counts']}" for k, v in doc["profiles"].items()))
    else:
        PROFILE_PATH.write_text(data)


if __name__ == "__main__":
    main()
