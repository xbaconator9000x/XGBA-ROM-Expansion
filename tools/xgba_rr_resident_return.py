"""Exact R65 reverse-travel preflight; never silently substitutes a species.

The native Ghost donor has Cyndersqil, not standard Cyndaquil. Its apparent
all-one-stat placeholders are real cutscene characters/objects, not free slots.
Until a reviewed native binding exists, a complete transfer must refuse before
arming the outbound request. A private escrow receipt is a recoverable
diagnostic, not a successful player-visible transfer.
"""
import argparse, json, struct
from pathlib import Path
from xgba_foreign_rr_battle_diagnostic import (
    check, digest, checked_sections, RR_LAYOUT, FR_LAYOUT, project_flash,
    GHOST_SAVE, RECORD, RR_SHA, SOURCE, u32, u16,
)
from xgba_shared_dex_rr import ORIGIN, row
from xgba_expansion_trainer_pages import private_create

R65_SAVE = '2a9f9abb2f1aa07425ce8aad43fdd0b514c0de21b6e355b97618f5c0bfe1f9ec'
CYND = 155
CANONICAL = ORIGIN + '.species.009b'

def ev_identity(raw):
    return tuple(struct.unpack_from('<II', raw))

def partida(raw, layout):
    generation, sections = checked_sections(raw, layout)
    off = sections[1]
    count = u32(raw, off + 0x34)
    check(count <= 6, 'native party count invalid')
    return generation, [raw[off+0x38+i*100:off+0x38+(i+1)*100] for i in range(count)]

def preflight(ghost, rr, native, original_rr, returned_rr):
    check(digest(ghost)==SOURCE and digest(rr)==RR_SHA,'exact original donors required')
    check(digest(native)==GHOST_SAVE and digest(returned_rr)==R65_SAVE,'exact reviewed native witness required')
    _, olds = partida(native,FR_LAYOUT)
    generation, cards = partida(returned_rr,RR_LAYOUT)
    _, projected = partida(project_flash(native,original_rr),RR_LAYOUT)
    check(generation==3 and len(cards)==2 and len(olds)==len(projected)==1,'native return party mismatch')
    check(digest(olds[0])==RECORD and cards[0]==projected[0],'translated Rowlet changed; reverse overlay not reviewed')
    check(len(set(map(ev_identity,cards)))==2,'duplicate party identity')
    check(cards[1][19]&7==2 and u16(cards[1],32)==CYND,'expected occupied native RR Cyndaquil')
    original_name=row(rr,0x14042cc,CYND,11)
    check(original_name.startswith(bytes.fromhex('bdede2d8d5e5e9dde0ff')),'RR Cyndaquil source name drift')
    # Compare EOS-normalised names only; same species number in two games is not identity.
    def name(b):return b.split(b'\xff',1)[0]
    native_names=[name(ghost[0x245ee0+i*11:0x245ee0+(i+1)*11]) for i in range(1,412)]
    check(name(original_name) not in native_names,'new native counterpart requires reviewed semantic binding')
    check(native_names[128-1]==bytes.fromhex('bdede2d8d9e6e7e5dde0'),'Ghost distinct-form witness drift')
    check(native_names[155-1]==bytes.fromhex('cdd7e3eadde0e0d5dde2'),'Ghost conflicting local ID witness drift')
    # Keep complete native raw bytes even for fields whose semantics are unresolved,
    # including held item, catch metadata, EV/IV, markings, status and PID/OT.
    entries=[]
    for i,(origin,canonical,raw,disposition) in enumerate([
        ('ghost-grey.1.0.5','ghost-grey.1.0.5.species.0001',olds[0],'native-exact-return'),
        (ORIGIN,CANONICAL,cards[1],'escrow-exact-needs-native-binding')
    ]):
        entries.append(dict(slot=i,origin=origin,canonical_id=canonical,
                            pid=ev_identity(raw)[0],ot=ev_identity(raw)[1],
                            sha256=digest(raw),record=raw.hex(),disposition=disposition))
    return dict(schema='xgba-r65-return-preflight-v1',source_save_sha256=digest(returned_rr),
                source_generation=generation,destination='ghost-grey.1.0.5',destination_donor_sha256=digest(ghost),
                route=3,arm_allowed=False,entries=entries,
                blockers=['Cyndaquil has no reviewed native Ghost Grey slot; ID155 is Scovillain and ID128 is Cyndersqil',
                          'RR native held item and move/ability semantics require destination binding'])

def write_receipt(receipt,path):
    check(receipt.get('arm_allowed') is False,'diagnostic cannot arm travel')
    with private_create(path,text=True) as f:
        json.dump(receipt,f,sort_keys=True,indent=2)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('ghost','rr','ghost_acquired','rr_original_seed','rr_returned_save','receipt'):p.add_argument(n,type=Path)
    a=p.parse_args()
    x=preflight(*(getattr(a,n).read_bytes() for n in ('ghost','rr','ghost_acquired','rr_original_seed','rr_returned_save')))
    write_receipt(x,a.receipt)
    print('REFUSED complete reverse travel; exact two-record custody receipt:',digest(a.receipt.read_bytes()))
