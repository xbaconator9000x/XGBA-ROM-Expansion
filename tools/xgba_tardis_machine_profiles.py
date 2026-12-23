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

from xgba_tardis_machine_bag import PROFILE_PATH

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
        if items["ITEM_POTION"]["pocket"] != "POCKET_ITEMS":
            raise ValueError("Potion pocket differs")
    else:
        ids = {k: int(v) for k, v in re.findall(r"^\s*(ITEM_\w+)\s*=\s*(\d+),", constants, re.M)}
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
        if not all(re.search(rf"\.pocket\s*=\s*{expected_pocket}\s*,", v) for v in entries["ITEM_POTION"]):
            raise ValueError("Potion pocket differs")
    moves_header = source("include/constants/moves.h")
    if any(not re.search(r"\bMOVE_" + move + r"\b", moves_header) for move in tm + hm):
        raise ValueError("Undeclared native move symbol")
    rules.append((ids["ITEM_POTION"], "item:POTION", "single-use", False))
    # Alias or ambiguous numeric IDs fail closed. All known key IDs stay local.
    if len({r[0] for r in rules}) != len(rules):
        raise ValueError("Duplicate native item ID")
    return {"pin": pin, "fingerprints": fingerprints, "machine_counts": [len(tm), len(hm)], "rules": sorted(rules)}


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
