"""Revised native D scene; preserve the prior exact walk and dialogue builders."""
import argparse
import json
from pathlib import Path
import struct
from xgba_tardis_d_direct_hns import BASE, digest, script, EVENT_SCRIPT
from xgba_tardis_johto_opening_dialogue import DOC_PIN

OPENING = "b7f6666d6f3840571e36156f7673f96bfcb73ee55b483738f5017b84f3c285d1"
FREE = 0x1ffc000
END = 0x1ffd000
CONTROLS = {"n": "\\n", "p": "\\p", "l": "\\l", "end": "$"}


def build_scene(serialized):
    if digest(serialized) != DOC_PIN:
        raise ValueError("exact approved dialogue required")
    sections = {x["id"]: x["lines"] for x in json.loads(serialized)["sections"]}
    greeting, box = sections["Greeting"], sections["Box"]
    assert greeting[1] == {"text": "You!", "end": "p"}
    assert greeting[8]["text"] == "The Name's D."
    assert box[19] == {"text": "the fu-past?", "end": "p"}
    greeting[8]["text"] = "The name's D."
    def strings(label, lines):
        return label+":\n"+"\n".join(
            '\t.string "'+x["text"]+(CONTROLS[x["end"]] if i<len(lines)-1 else "$")+'"'
            for i,x in enumerate(lines))+"\n"
    event = EVENT_SCRIPT[:EVENT_SCRIPT.index("XgbaProfessor_Text_Greeting:\n")]
    def after(old, next_label, movement):
        nonlocal event
        anchor=f"\tmsgbox {old}, MSGBOX_DEFAULT\n\tclosemessage\n"
        replacement=(anchor+f"\tapplymovement OBJ_EVENT_ID_PLAYER, {movement}\n"
                     f"\twaitmovement 0\n\tmsgbox {next_label}, MSGBOX_DEFAULT\n\tclosemessage\n")
        if event.count(anchor)!=1:
            raise ValueError("event choreography anchor")
        event=event.replace(anchor,replacement)
    after("XgbaProfessor_Text_Greeting","XgbaProfessor_Text_GreetingContinue","XgbaProfessor_PlayerFaceD")
    after("XgbaProfessor_Text_Box","XgbaProfessor_Text_BoxContinue","XgbaProfessor_PlayerSurprise")
    event += """XgbaProfessor_PlayerFaceD:
\tface_right
\tstep_end
XgbaProfessor_PlayerSurprise:
\temote_exclamation_mark
\tjump_in_place_up
\tface_right
\tstep_end
"""
    names = [("Greeting", greeting[:2]), ("GreetingContinue", greeting[2:]),
             ("Box", box[:20]), ("BoxContinue", box[20:])]
    names += [(name,sections[name]) for name in ("Research","Farewell","Again")]
    return event+"".join(strings("XgbaProfessor_Text_"+name, lines) for name, lines in names)


def install(raw, serialized):
    if digest(raw)!=OPENING:
        raise ValueError("exact R81 opening cartridge required")
    event=build_scene(serialized)
    old_code, old=script(BASE+0x1ff0000)
    code, new=script(BASE+FREE,event)
    if len(code)>END-FREE or raw[FREE:FREE+len(code)]!=b"\xff"*len(code):
        raise ValueError("native scene free span drift")
    out=bytearray(raw)
    out[FREE:FREE+len(code)]=code
    # The only outside script owners are the native object talk, the two
    # coordinate event triggers, map frame script, and map transition script.
    anchors={"XgbaProfessor_Talk":(0x1ff0888,),
             "XgbaProfessor_Introduce":(0x1ff08fc,0x1ff090c,0x1ff0930),
             "Transition":(0x1ff0939,)}
    for label, positions in anchors.items():
        needle=struct.pack("<I",old[label]); ptr=struct.pack("<I",new[label])
        for pos in positions:
            if raw[pos:pos+4]!=needle:
                raise ValueError("external native scene owner drift: "+label)
            out[pos:pos+4]=ptr
    return bytes(out)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("cartridge","approved_dialogue","output"):p.add_argument(name,type=Path)
    a=p.parse_args()
    result=install(a.cartridge.read_bytes(),a.approved_dialogue.read_bytes())
    with a.output.open("xb") as f:f.write(result)
    print(digest(result))
