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

HNS_ORIGIN="heart-soul.2.0.6"
HNS_CART="cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191"
HNS_LUCKY_EGG=470
HNS_LUCKY_ROW="bda4f687e1a5e2da0b39a2406ae220dd200178e1c3c5f77f424861cd1c18473f"
HNS_LUCKY_DESC="cdc329efe2c36e309a466554607ca763bb8a41fcf924ec04580f9427a7f8e383"
HNS_PRETTY_FEATHER=156
HNS_PRETTY_FEATHER_ROW="3354b59efecd582f528ccf02d8dff723b9ed69df81f5ad78071ad4ccfe7be3e1"

def review_hns_lucky_egg(rom):
    """Exact original H&S 2.0.6 native matched wild encounter witness only."""
    if not isinstance(rom,bytes) or len(rom)!=0x2000000 or sha256(rom).hexdigest()!=HNS_CART:
        raise ValueError("Exact original H&S held-effect donor required")
    base=0x78efc0
    if struct.unpack_from("<I",rom,0x1c8)[0]!=0x08000000+base:
        raise ValueError("H&S native held-effect registry drift")
    row=rom[base+44*HNS_LUCKY_EGG:base+44*(HNS_LUCKY_EGG+1)]
    other=rom[base+44*HNS_PRETTY_FEATHER:base+44*(HNS_PRETTY_FEATHER+1)]
    if (sha256(row).hexdigest()!=HNS_LUCKY_ROW or tuple(row[28:30])!=(39,0)
            or row[30]&3 or sha256(other).hexdigest()!=HNS_PRETTY_FEATHER_ROW
            or tuple(other[28:30])!=(0,0)):
        raise ValueError("H&S Lucky Egg or excluded ID156 identity drift")
    def native_text(ptr):
        start=ptr-0x08000000
        if not 0<=start<len(rom):raise ValueError("H&S native item text pointer")
        end=rom.find(b"\xff",start,min(start+512,len(rom)))
        if end<start:raise ValueError("H&S native item text terminator")
        return rom[start:end+1]
    desc=native_text(struct.unpack_from("<I",row,12)[0])
    # Explicit native uppercase name and disjoint alternate row. The exact
    # donor's ID156 is PRETTY FEATHER, not Lucky Egg.
    def name(r):
        return ''.join(chr(65+v-0xbb) if 0xbb<=v<=0xd4 else ' ' if v==0 else '?' for v in native_text(struct.unpack_from("<I",r,20)[0])[:-1])
    if (sha256(desc).hexdigest()!=HNS_LUCKY_DESC or name(row)!="LUCKY EGG"
            or name(other)!="PRETTY FEATHER"):
        raise ValueError("H&S native held-effect name/description drift")
    return dict(origin=HNS_ORIGIN,origin_sha256=HNS_CART,native_item_id=HNS_LUCKY_EGG,
        identity="held:LUCKY_EGG",native_hold_effect=39,native_hold_parameter=0,
        record_sha256=HNS_LUCKY_ROW,description_sha256=HNS_LUCKY_DESC,
        evidence="R168-independent-native-wild-battle-save-cold-pair",
        observed_context="one eligible original-trainer level-5 Cyndaquil defeats a naturally encountered level-2 Route29 Hoothoot",
        xp_control=14,xp_held=21,observed_bonus_numerator=3,observed_bonus_denominator=2,
        held_item_retained=True,destination_behavior="native-unmapped",transfer_policy="origin-local")

FR_ORAN_BERRY=139
FR_ORAN_ROW="83ca30e0b308c0be3ced8d625c8dcbd33c9774f7cdc90a4edb994bdba934917e"
FR_ORAN_DESC="4aec265684a2eab032c53efee93275e1f9e8ca2976a6dd2aaacc20823a569673"

def review_firered_oran_berry(rom):
    """Exact native held consumption witness, independent of bag projection."""
    if not isinstance(rom,bytes) or len(rom)!=0x1000000 or sha256(rom).hexdigest()!=FR_CART:
        raise ValueError("Exact original FireRed held-effect donor required")
    base=0x3db028
    if struct.unpack_from('<I',rom,0x1c8)[0]!=0x08000000+base:
        raise ValueError("Native held-effect registry drift")
    row=rom[base+44*FR_ORAN_BERRY:base+44*(FR_ORAN_BERRY+1)]
    if (sha256(row).hexdigest()!=FR_ORAN_ROW or tuple(row[18:20])!=(1,10)
        or struct.unpack_from('<H',row,14)[0]!=FR_ORAN_BERRY or row[26]!=5):
        raise ValueError("Native Oran Berry item identity drift")
    start=struct.unpack_from('<I',row,20)[0]-0x08000000
    if not 0<=start<len(rom):raise ValueError("Native description pointer")
    end=rom.find(b'\xff',start,min(start+512,len(rom)))
    if end<start or sha256(rom[start:end+1]).hexdigest()!=FR_ORAN_DESC:
        raise ValueError("Native Oran Berry description drift")
    return dict(origin=FR_ORIGIN,origin_sha256=FR_CART,native_item_id=FR_ORAN_BERRY,
        identity="held:ORAN_BERRY",native_hold_effect=1,native_hold_parameter=10,
        record_sha256=FR_ORAN_ROW,description_sha256=FR_ORAN_DESC,
        evidence="R169-native-held-consumption-save-cold",
        observed_context="native level-5 Bulbasaur against rival level-5 Charmander; isolated synthetic held item fixture",
        hp_before=10,hp_after=20,hp_max=21,hp_restored=10,
        held_item_retained=False,destination_behavior="native-unmapped",transfer_policy="origin-local")

HNS_ORAN_BERRY=520
HNS_ORAN_ROW="2526d38f61cc48e73517499e54b26038419268cb639bc3ec2ececd9adbf07fdb"
HNS_ORAN_DESC="cd9a32463106dd4c71bf10bfdd39deef5eb72f737b6fe91cb2efdfffe625c84f"

def review_hns_oran_berry(rom):
    """Exact native original H&S held consumption, not a transfer adapter."""
    if not isinstance(rom,bytes) or len(rom)!=0x2000000 or sha256(rom).hexdigest()!=HNS_CART:
        raise ValueError("Exact original H&S held-effect donor required")
    base=0x78efc0
    if struct.unpack_from('<I',rom,0x1c8)[0]!=0x08000000+base:
        raise ValueError("H&S native held-effect registry drift")
    row=rom[base+44*HNS_ORAN_BERRY:base+44*(HNS_ORAN_BERRY+1)]
    if (sha256(row).hexdigest()!=HNS_ORAN_ROW or tuple(row[28:30])!=(1,10) or row[30]&3):
        raise ValueError("H&S native Oran Berry identity drift")
    def native_text(ptr):
        start=ptr-0x08000000
        if not 0<=start<len(rom):raise ValueError("H&S native item text pointer")
        end=rom.find(b'\xff',start,min(start+512,len(rom)))
        if end<start:raise ValueError("H&S native item text terminator")
        return rom[start:end+1]
    desc=native_text(struct.unpack_from('<I',row,12)[0]);name=native_text(struct.unpack_from('<I',row,20)[0])
    if (sha256(desc).hexdigest()!=HNS_ORAN_DESC or ''.join(chr(65+v-0xbb) if 0xbb<=v<=0xd4 else ' ' if v==0 else '?' for v in name[:-1])!='ORAN BERRY'):
        raise ValueError("H&S native Oran Berry description/name drift")
    return dict(origin=HNS_ORIGIN,origin_sha256=HNS_CART,native_item_id=HNS_ORAN_BERRY,
        identity='held:ORAN_BERRY',native_hold_effect=1,native_hold_parameter=10,
        record_sha256=HNS_ORAN_ROW,description_sha256=HNS_ORAN_DESC,
        evidence='R170-native-held-consumption-save-cold',
        observed_context='native level-5 Cyndaquil against naturally encountered level-2 Route29 Hoothoot; isolated synthetic held item fixture',
        hp_before=10,hp_after=20,hp_max=20,hp_restored=10,
        held_item_retained=False,destination_behavior='native-unmapped',transfer_policy='origin-local')

HNS_LEFTOVERS=472
HNS_LEFTOVERS_ROW="e934a08ecca3ba650c906e0771f4c10bde5b6a55e68754ebe1efaa4e228768c6"
HNS_LEFTOVERS_DESC="bbf70f79aadd2933fb765e2e709823f2c18139a4b368248ac5c790a6389a7de8"

def review_hns_leftovers(rom):
    """Exact original H&S persistent held-healing witness only."""
    if not isinstance(rom,bytes) or len(rom)!=0x2000000 or sha256(rom).hexdigest()!=HNS_CART:
        raise ValueError("Exact original H&S held-effect donor required")
    base=0x78efc0
    if struct.unpack_from('<I',rom,0x1c8)[0]!=0x08000000+base:
        raise ValueError("H&S native held-effect registry drift")
    row=rom[base+44*HNS_LEFTOVERS:base+44*(HNS_LEFTOVERS+1)]
    if sha256(row).hexdigest()!=HNS_LEFTOVERS_ROW or tuple(row[28:30])!=(41,10) or row[30]&3:
        raise ValueError("H&S native Leftovers item identity drift")
    def native_text(ptr):
        start=ptr-0x08000000
        if not 0<=start<len(rom):raise ValueError("H&S native item text pointer")
        end=rom.find(b'\xff',start,min(start+512,len(rom)))
        if end<start:raise ValueError("H&S native item text terminator")
        return rom[start:end+1]
    desc=native_text(struct.unpack_from('<I',row,12)[0]);name=native_text(struct.unpack_from('<I',row,20)[0])
    if sha256(desc).hexdigest()!=HNS_LEFTOVERS_DESC or ''.join(chr(65+v-0xbb) if 0xbb<=v<=0xd4 else ' ' if v==0 else '?' for v in name[:-1])!='LEFTOVERS':
        raise ValueError("H&S native Leftovers name/description drift")
    return dict(origin=HNS_ORIGIN,origin_sha256=HNS_CART,native_item_id=HNS_LEFTOVERS,
        identity='held:LEFTOVERS',native_hold_effect=41,native_hold_parameter=10,
        record_sha256=HNS_LEFTOVERS_ROW,description_sha256=HNS_LEFTOVERS_DESC,
        evidence='R171-native-persistent-held-heal-save-cold',
        observed_context='native level-5 Cyndaquil against naturally encountered level-3 Route29 Sentret; isolated synthetic held item fixture',
        hp_max=20,observed_hp_ticks=[[14,15],[12,13]],
        subsequent_native_turn_end_hp=14,
        observed_hp_restored_per_tick=1,held_item_retained=True,
        destination_behavior='native-unmapped',transfer_policy='origin-local')
