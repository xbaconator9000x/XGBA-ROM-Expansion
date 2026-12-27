"""Install the approved Dec 26 dialogue in the exact local H&S walk cartridge."""
import argparse
import json
from pathlib import Path
import struct

from xgba_tardis_d_direct_hns import BASE, digest, script, txt
from xgba_tardis_recover_hns_walk import WALK

PROFESSOR = ("Greeting", "Box", "Research", "Farewell", "Again")
OLD_INTRO = "You found a strange phonebox!\fIt can travel through space, time,\nand even other dimensions!\fWhere would you like to go?$"
DOC_PIN = "a1e81046ea97462e76e5d7ea19200e3a7c77bfcd69abe17231d6579b3eee40bf"


def install(raw, serialized):
    if digest(raw) != WALK or digest(serialized) != DOC_PIN:
        raise ValueError("exact reviewed H&S walk cartridge and approved dialogue required")
    controls = {"n": "\n", "p": "\f", "l": "\v", "end": "$"}
    sections = {row["id"]: row["lines"] for row in json.loads(serialized)["sections"]}
    output = bytearray(raw)
    cursor = 0x1ffd000

    def replace(section, address, first, last):
        nonlocal cursor
        old = struct.pack("<I", address)
        where = [pos for pos in range(first, last-3) if raw[pos:pos+4] == old]
        if len(where) != 1 or raw[where[0]-2:where[0]] != b"\x0f\x00":
            raise ValueError(f"reviewed text pointer drift: {section}")
        payload = txt("".join(x["text"] + controls[x["end"]] for x in sections[section]))
        end = cursor + len(payload)
        if end > 0x1fff000 or raw[cursor:end] != b"\xff" * len(payload):
            raise ValueError("dialogue relocation span occupied")
        output[cursor:end] = payload
        struct.pack_into("<I", output, where[0], BASE+cursor)
        cursor = end

    entry = 0x1ff0000
    code, labels = script(BASE+entry)
    if raw[entry:entry+len(code)] != code:
        raise ValueError("original D script drift")
    for name in PROFESSOR:
        replace(name, labels["XgbaProfessor_Text_"+name], entry,
                labels["XgbaProfessor_Text_Greeting"]-BASE)
    old = raw.index(txt(OLD_INTRO), 0x1fff000)
    replace("JohtoIntro", BASE+old, 0x1fff000, old)
    return bytes(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("cartridge", "approved_dialogue", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    result = install(a.cartridge.read_bytes(), a.approved_dialogue.read_bytes())
    with a.output.open("xb") as f:
        f.write(result)
    print(digest(result))
