"""Read-only exact RR native extended sector persistence diagnosis.

A core-section checksum is insufficient: fixed sectors 30/31 are not
covered by the core-bank checksums. No repair, inferred items or mutation.
"""
from hashlib import sha256
from xgba_tardis_rr_bag import validate_rom, slots
from xgba_tardis_shared_potion import checked_sections
from xgba_tardis_rr_party_witness import RR_LAYOUT

SECTOR_SIZE=4096
PAYLOAD=4080
RAM_OFFSET={30:0x3c038,31:0x3d028}

def audit(rom, flash, live=None, cold=None):
    validate_rom(rom)
    if len(flash)!=32*SECTOR_SIZE: raise ValueError('expected complete native Flash')
    if any(x is not None and len(x)!=0x40000 for x in (live,cold)):
        raise ValueError('expected complete native EWRAM snapshot')
    generation,_=checked_sections(flash,RR_LAYOUT)
    sectors={}
    for i,ram in RAM_OFFSET.items():
        sector=flash[i*SECTOR_SIZE:(i+1)*SECTOR_SIZE]
        payload=sector[:PAYLOAD]
        row={'footer_zero':sector[PAYLOAD:]==bytes(16),'payload_sha256':sha256(payload).hexdigest()}
        if live is not None:
            diffs=[j for j,(a,b) in enumerate(zip(payload,live[ram:ram+PAYLOAD])) if a!=b]
            row.update(live_mismatch_count=len(diffs),first_live_mismatch=diffs[0] if diffs else None)
        if cold is not None:
            row['cold_matches_flash']=payload==cold[ram:ram+PAYLOAD]
        sectors[i]=row
    try: slots(rom,flash)
    except ValueError as exc: failure=str(exc)
    else: failure=None
    safe=failure is None and all(not v.get('live_mismatch_count',0) and v.get('cold_matches_flash',True) for v in sectors.values())
    return {'generation':generation,'flash_sha256':sha256(flash).hexdigest(),'sectors':sectors,'safe':safe,'failure':failure}

def require_boxed_departure(rom,flash,live=None,cold=None):
    result=audit(rom,flash,live,cold)
    if not result['safe']: raise ValueError('RR native extended save not intact; boxed departure refused')
    return result
