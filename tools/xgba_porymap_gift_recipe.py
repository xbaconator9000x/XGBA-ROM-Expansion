"""Schema-checked authoring for Cedar's sidecar-driven gift, not executable scripts."""
import argparse
import json
from pathlib import Path

PATH = "xgba/quests/cedar.json"
ID = "rhh.q.cedar.01"
ITEMS = {"ITEM_NEST_BALL": 8, "ITEM_GREAT_BALL": 2}
PUNCTUATION = {" ": 0x00, "!": 0xAB, "?": 0xAC, ".": 0xAD}
DEFAULT = dict(schema=1, item="ITEM_NEST_BALL", count=1,
               dialogue=["Explore the trees today.", "A gift for the bush trail!"])
ALTERNATE = dict(schema=1, item="ITEM_GREAT_BALL", count=1,
                 dialogue=["The surf is up at Cedar!", "A gift for the coast!"])


def gift_bytes(recipe):
    if not isinstance(recipe, dict) or set(recipe) != {"schema", "item", "count", "dialogue"}:
        raise ValueError("invalid gift recipe fields")
    if type(recipe["schema"]) is not int or recipe["schema"] != 1:
        raise ValueError("unsupported gift schema")
    if type(recipe["item"]) is not str or recipe["item"] not in ITEMS or type(recipe["count"]) is not int or recipe["count"] != 1:
        raise ValueError("gift recipe allows one supported Poké Ball")
    dialogue=recipe["dialogue"]
    if type(dialogue) is not list or len(dialogue)!=2:
        raise ValueError("exactly two dialogue lines are required")
    encoded=[]
    for line in dialogue:
        if type(line) is not str or not 1<=len(line)<=30 or line!=line.strip():
            raise ValueError("each dialogue line must have 1–30 allowed chars without edge spaces")
        data=bytearray()
        for char in line:
            if char in PUNCTUATION:
                byte=PUNCTUATION[char]
            elif "A"<=char<="Z":
                byte=0xBB+ord(char)-ord("A")
            elif "a"<=char<="z":
                byte=0xD5+ord(char)-ord("a")
            else:
                raise ValueError(f"unsupported native dialogue character {char!r}")
            data.append(byte)
        encoded.append(bytes(data+b"\xff").ljust(32,b"\0"))
    return b"CQ1\0"+bytes([ITEMS[recipe["item"]],recipe["count"],0,0])+b"".join(encoded)


GLUE = r"""
/* Cedar recipe data only. No bytes from this page are executed or used as pointers. */
static bool8 XgbaCreatorGiftLineValid(const u8 *text)
{
    u32 len = 0;
    while (len < 32u && text[len] != 0xFFu)
    {
        const u8 c = text[len];
        if (!(c == 0x00u || (c >= 0xABu && c <= 0xADu) || (c >= 0xBBu && c <= 0xEEu)))
            return FALSE;
        ++len;
    }
    if (!len || len > 30u || text[0] == 0 || text[len - 1] == 0)
        return FALSE;
    while (++len < 32u)
        if (text[len] != 0)
            return FALSE;
    return TRUE;
}
static bool8 XgbaCreatorReadGift(bool8 populateScriptVariables)
{
    const u8 *page;
    u32 i;
    bool8 valid = FALSE;
    if (XgbaExpansionPageAcquire("rhh.q.cedar.01", 72u) != 72u)
        goto end;
    page = XgbaExpansionPageData();
    if (page == NULL || page[0] != 'C' || page[1] != 'Q' || page[2] != '1' || page[3] != 0
        || (page[4] != ITEM_NEST_BALL && page[4] != ITEM_GREAT_BALL)
        || page[5] != 1u || page[6] != 0 || page[7] != 0
        || !XgbaCreatorGiftLineValid(page + 8u) || !XgbaCreatorGiftLineValid(page + 40u))
        goto end;
    if (populateScriptVariables)
    {
        gSpecialVar_0x8000 = page[4];
        gSpecialVar_0x8001 = page[5];
        for (i = 0; i < 32u; ++i)
        {
            gStringVar1[i] = page[8u+i];
            gStringVar2[i] = page[40u+i];
        }
    }
    valid = TRUE;
end:
    XgbaExpansionPageRelease();
    return valid;
}

u16 XgbaCreatorLoadGift(void)
{
    if (gSaveBlock1Ptr->location.mapGroup != MAP_GROUP(MAP_XGBA_CEDAR_ROOM)
        || gSaveBlock1Ptr->location.mapNum != MAP_NUM(MAP_XGBA_CEDAR_ROOM))
        return FALSE;
    return XgbaCreatorReadGift(TRUE);
}

"""


def seed(project: Path, variant: str):
    recipe=ALTERNATE if variant == "coast" else DEFAULT
    gift_bytes(recipe)
    path=project/PATH
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(recipe,indent=2)+"\n")
    script=project/"data/maps/XgbaCedarRoom/scripts.inc"
    raw=script.read_text()
    if "XgbaCreatorLoadGift" in raw:
        return
    check="    faceplayer\n"
    if raw.count(check)!=1 or "giveitem ITEM_NEST_BALL, 1" not in raw:
        raise ValueError("expected the CEDAR source-only v4 native quest")
    raw=raw.replace(check,check+"    specialvar VAR_RESULT, XgbaCreatorLoadGift\n"
                            +"    goto_if_eq VAR_RESULT, FALSE, XgbaCedarRoom_EventScript_Unavailable\n")
    raw=raw.replace("giveitem ITEM_NEST_BALL, 1","giveitem VAR_0x8000, VAR_0x8001")
    old=r'''    .string "Welcome to Cedar Room! Take this\n"
    .string "for your next walk in the bush.$"'''
    new=r'''    .string "{STR_VAR_1}\n"
    .string "{STR_VAR_2}$"'''
    if raw.count(old)!=1:
        raise ValueError("expected the original fixed offer text")
    raw=raw.replace(old,new).replace("I already gave you a NEST BALL.","I already gave you a gift.")
    raw+=r'''
XgbaCedarRoom_EventScript_Unavailable::
    msgbox XgbaCedarRoom_Text_Unavailable, MSGBOX_DEFAULT
    release
    end

XgbaCedarRoom_Text_Unavailable:
    .string "The exhibit is unavailable.$"
'''
    script.write_text(raw)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--variant",choices=("bush","coast"),default="bush")
    a=p.parse_args()
    seed(a.source,a.variant)
