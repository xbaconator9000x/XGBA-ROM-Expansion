"""Narrow reversible Pidgey condition adapter for the transfer coordinator.

Only reviewed same-level, same-moves HP (including fainted), PP and
friendship may change. Audited FR-only major status is preserved during escrow
through incompatible worlds, never projected to Odyssey without its ABI. The exact captured Odyssey raw100 anchor remains
immutable. Native play, XP/level/EV changes and cross-engine status require
separate ABI review. Never infer a change from a stale/dormant snapshot.
"""
from xgba_tardis_odyssey_pidgey_projection import (
    project_fr, require, PP, valid_fr_status,
)
from xgba_tardis_odyssey_shared import validate_pidgey
from xgba_tardis_party import pack_record, unpack_record, u16, u32, put16, put32

def validate_condition(original, condition):
    """Validate a canonical overlay against the pinned untouched original."""
    original = validate_pidgey(original)
    require(type(condition) is dict and set(condition) in ({"hp", "pp", "friendship"},
                          {"hp", "pp", "friendship", "fr_status"}),
            "Invalid Pidgey condition overlay geometry")
    hp, pp, friendship = condition["hp"], condition["pp"], condition["friendship"]
    require(type(hp) is int and 0 <= hp <= u16(original, 88),
            "Pidgey HP outside reviewed range")
    require(type(pp) is list and len(pp) == len(PP)
            and all(type(n) is int and 0 <= n <= cap for n, cap in zip(pp, PP)),
            "Pidgey PP outside reviewed native capacity")
    require(type(friendship) is int and 0 <= friendship <= 255,
            "Invalid Pidgey friendship")
    if "fr_status" in condition:
        require(valid_fr_status(condition["fr_status"]) and condition["fr_status"] != 0,
                "Invalid or redundant FireRed-only Pidgey status")
    return original

def original_condition(original):
    original = validate_pidgey(original)
    return {"hp": u16(original, 86), "pp": list(original[52:56]),
            "friendship": original[41]}

def native_od_condition(original, condition):
    """Create exact Odyssey plaintext raw100, changing only audited bytes."""
    original = validate_condition(original, condition)
    require("fr_status" not in condition,
            "Pidgey has FireRed-only status; cure it in FireRed before returning to Odyssey")
    out = bytearray(original)
    out[41] = condition["friendship"]
    out[52:56] = bytes(condition["pp"])
    put16(out, 86, condition["hp"])
    return bytes(out)

def native_fr_condition(original, condition):
    """Encode native stock FR ciphertext/checksum with identical conditions."""
    original = validate_condition(original, condition)
    native = project_fr(original)
    _, _, blocks = unpack_record(native)
    growth, attacks = bytearray(blocks["G"]), bytearray(blocks["A"])
    growth[9] = condition["friendship"]
    attacks[8:12] = bytes(condition["pp"])
    blocks["G"], blocks["A"] = bytes(growth), bytes(attacks)
    tail = bytearray(native[80:])
    put16(tail, 6, condition["hp"])
    put32(tail, 0, condition.get("fr_status", 0))
    return pack_record(native[:32], blocks, bytes(tail))

def read_fr_condition(original, actual):
    """Reconcile only a known active FR record; all other bytes must match."""
    require(len(actual) == 100, "Invalid native Pidgey card")
    _, _, blocks = unpack_record(actual)
    condition = {"hp": u16(actual, 86), "pp": list(blocks["A"][8:12]),
                 "friendship": blocks["G"][9]}
    status = u32(actual, 80)
    if status:
        condition["fr_status"] = status
    expected = native_fr_condition(original, condition)
    require(actual == expected, "Unreviewed native FR Pidgey mutation")
    return condition

def native_fr_box(original, condition=None):
    """Reviewed FR native box record, full PP and no party-only condition."""
    original=validate_pidgey(original)
    condition=original_condition(original) if condition is None else condition
    validate_condition(original,condition)
    require(condition["hp"]==u16(original,88) and condition["pp"]==list(PP)
            and "fr_status" not in condition,"Boxed Pidgey must have native healed condition")
    return native_fr_condition(original,condition)[:80]

def read_fr_box(original,actual):
    """Losslessly reconcile exact owned raw80 after native FR PC deposit."""
    require(len(actual)==80,"Invalid FireRed Pidgey box record")
    _,_,blocks=unpack_record(actual+bytes(20))
    c=original_condition(original)
    c["friendship"]=blocks["G"][9]
    c["pp"]=list(blocks["A"][8:12])
    require(native_fr_box(original,c)==actual,"Unreviewed FireRed Pidgey box mutation")
    return c

def read_od_condition(original, actual):
    require(len(actual) == 100, "Invalid native Pidgey card")
    condition = {"hp": u16(actual, 86), "pp": list(actual[52:56]),
                 "friendship": actual[41]}
    expected = native_od_condition(original, condition)
    require(actual == expected, "Unreviewed native Odyssey Pidgey mutation")
    return condition

def update_wild_condition(wild, condition):
    """Keep the exact original record, store only non-default mutable overlay."""
    original = validate_condition(bytes.fromhex(wild["record"]), condition)
    if condition == original_condition(original):
        wild.pop("condition", None)
    else:
        wild["condition"] = {"hp": condition["hp"], "pp": list(condition["pp"]),
                             "friendship": condition["friendship"]}
        if "fr_status" in condition:
            wild["condition"]["fr_status"] = condition["fr_status"]

def wild_native_od(wild):
    original = validate_pidgey(bytes.fromhex(wild["record"]))
    return native_od_condition(original, wild.get("condition", original_condition(original)))
