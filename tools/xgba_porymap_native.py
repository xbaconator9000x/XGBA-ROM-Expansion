"""Opt-in native ingress gate for one required external Emerald layout."""
from contextlib import contextmanager
from pathlib import Path
import re

from xgba_expansion_source_adapter import _one
from xgba_porymap_gift_recipe import GLUE

_AVAILABILITY = r"""
/* Authoring fixture, not a change to optional stock-map overrides. */
bool8 XgbaCreatorGridAvailable(const struct MapHeader *header)
{
    const struct MapLayout *layout;
    char base[20], page[XGBA_FIELD_ID_SIZE];
    u32 bytes, got;
    if (!header || !header->mapLayoutId ||
        (layout = header->mapLayout) == NULL ||
        GetMapLayout(header->mapLayoutId) != layout)
        return FALSE;
    if (layout->width <= 0 || layout->height <= 0 ||
        (u32)layout->width > (XGBA_FIELD_CHUNK / 2u) / (u32)layout->height)
        return FALSE;
    bytes = 2u * (u32)layout->width * (u32)layout->height;
    XgbaExpansionMakeLayoutId(base, 'm', header->mapLayoutId);
    if (!XgbaExpansionChunkId(page, base, 0u))
        return FALSE;
    got = XgbaExpansionPageAcquire(page, bytes);
    XgbaExpansionPageRelease();
    return got == bytes;
}

"""
_MATCH = """            if (warpEvent->elevation == elevation || warpEvent->elevation == ELEVATION_TRANSITION)
                return i;
"""
_BASE = "static inline u16 GetBorderBlockAt(int x, int y)"
_GATE = """            if (warpEvent->elevation == elevation || warpEvent->elevation == ELEVATION_TRANSITION)
            {
                if (warpEvent->mapGroup == MAP_GROUP(@MAP@) && warpEvent->mapNum == MAP_NUM(@MAP@)
                 && !XgbaCreatorGridAvailable(Overworld_GetMapHeaderByGroupAndId(warpEvent->mapGroup, warpEvent->mapNum)))
                    return WARP_ID_NONE;
                return i;
            }
"""


def transform(fieldmap: str, avatar: str, map_id: str) -> tuple[str, str]:
    if not re.fullmatch(r"MAP_[A-Z0-9_]+", map_id) or map_id == "MAP_DYNAMIC":
        raise ValueError("invalid authored map constant")
    if "static bool8 XgbaExpansionChunkId(" not in fieldmap:
        raise ValueError("native XGBA fieldmap adapter must be staged first")
    fieldmap = _one(fieldmap, _BASE, _AVAILABILITY + _BASE, "creator grid preflight")
    avatar = _one(avatar, _MATCH, _GATE.replace("@MAP@", map_id), "creator warp gate")
    avatar = _one(avatar, "static s8 GetWarpEventAtPosition(struct MapHeader *, u16, u16, u8);",
                  "extern bool8 XgbaCreatorGridAvailable(const struct MapHeader *);\n"
                  "static s8 GetWarpEventAtPosition(struct MapHeader *, u16, u16, u8);",
                  "creator warp gate prototype")
    return fieldmap, avatar


@contextmanager
def stage_ingress(source: Path, map_id: str, *, external_gift=False):
    paths = tuple(source / "src" / n for n in ("fieldmap.c", "field_control_avatar.c"))
    before = tuple(p.read_bytes() for p in paths)
    after = transform(*(b.decode("utf-8") for b in before), map_id)
    if external_gift:
        if map_id != "MAP_XGBA_CEDAR_ROOM":
            raise ValueError("only Cedar has the external quest schema")
        field, avatar = after
        field = _one(field, '#include "global.h"', '#include "global.h"\n#include "event_data.h"\n'
                     '#include "string_util.h"\n#include "constants/items.h"\n#include "constants/maps.h"', "recipe headers")
        field = _one(field, _AVAILABILITY, GLUE+_AVAILABILITY.replace("return got == bytes;",
                     "return got == bytes && XgbaCreatorReadGift(FALSE);"), "recipe required by Cedar")
        specials = source/"data/specials.inc"
        old_specials = specials.read_bytes()
        paths += (specials,)
        before += (old_specials,)
        after = (field, avatar, old_specials.decode()+"\n\tdef_special XgbaCreatorLoadGift\n")
    try:
        for p, s in zip(paths, after, strict=True):
            p.write_bytes(s.encode("utf-8"))
        yield
    finally:
        for p, b in zip(paths, before, strict=True):
            p.write_bytes(b)
