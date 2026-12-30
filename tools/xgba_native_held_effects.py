"""Read-only origin-specific native held-effect reviews; never an item writer."""
from hashlib import sha256
import struct

FR_ORIGIN="firered-stock.1.0"
FR_CART="3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac"
FR_LUCKY_EGG=197
FR_LUCKY_ROW="df892dbc25528b92e9a9594e0222d9929dc0dba1c3eabe4bd549e91f78af7a88"
FR_LUCKY_DESC="01e759b0f23d3b8e209d856a4bb066163117ff9a05864f2f570c45b2f741f107"

def review_firered_lucky_egg(rom):
    """Exact original FireRed native paired battle review.

    This is origin-specific evidence of the observed eligible trainer battle.
    It is not a destination mapping, a runtime injection, or a blanket XP rule.
    """
    if not isinstance(rom,bytes) or len(rom)!=0x1000000 or sha256(rom).hexdigest()!=FR_CART:
        raise ValueError("Exact original FireRed held-effect donor required")
    base=0x3db028
    if struct.unpack_from("<I",rom,0x1c8)[0]!=0x08000000+base:
        raise ValueError("Native held-effect registry drift")
    row=rom[base+44*FR_LUCKY_EGG:base+44*(FR_LUCKY_EGG+1)]
    if (sha256(row).hexdigest()!=FR_LUCKY_ROW or tuple(row[18:20])!=(40,0)
            or struct.unpack_from("<H",row,14)[0]!=FR_LUCKY_EGG or row[26]!=1):
        raise ValueError("Native Lucky Egg item identity drift")
    start=struct.unpack_from("<I",row,20)[0]-0x08000000
    if not 0<=start<len(rom):raise ValueError("Native description pointer")
    end=rom.find(b"\xff",start,min(start+512,len(rom)))
    if end<start or sha256(rom[start:end+1]).hexdigest()!=FR_LUCKY_DESC:
        raise ValueError("Native Lucky Egg description drift")
    return dict(origin=FR_ORIGIN,origin_sha256=FR_CART,native_item_id=FR_LUCKY_EGG,
        identity="held:LUCKY_EGG",native_hold_effect=40,native_hold_parameter=0,
        record_sha256=FR_LUCKY_ROW,description_sha256=FR_LUCKY_DESC,
        evidence="R167-independent-native-battle-save-cold-pair",
        observed_context="one eligible original-trainer Bulbasaur defeats level-5 rival Charmander",
        xp_control=69,xp_held=103,observed_bonus_numerator=3,observed_bonus_denominator=2,
        held_item_retained=True,destination_behavior="native-unmapped",transfer_policy="origin-local")
