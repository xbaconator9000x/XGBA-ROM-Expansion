"""Private silent native accepted TM35 teaching/settlement/Save/cold fixture.
Input exact owner-supplied RR donor, original private seed and local mGBA.
Only receipt JSON printed. No ROM, save, audio or image exported.
"""
from pathlib import Path
import argparse,json
from xgba_tm_acquired_policy import *
from xgba_rr_held_xp_battle import NativeSession,BOOT
from xgba_tardis_rr_tm import native,teaching_fixture
from xgba_item_compatibility import HNS_ID,RR_ID

SEED_SHA='32c5ced6c151a2262f93d6b0e00a093edb1d0c12ed0ad919a0b89cc568d8c5d0'
SELECT='s8 -60 d8 -50 a8 -150 r8 -120 a8 -60 a8 -120 a8 -60 a8 -80'
LEARN='a8 -80 a8 -120 a8 -180 a8 -180 a8 -180 b8 -100 b8 -180 b8 -180'
SAVE='d8 -60 d8 -60 a8 -100 a8 -150 a8 -1200 a8 -120'
LEDGER=((SEMANTIC,'reusable',1),(SEMANTIC,'single-use',2))

def ticket(origin,slot):
    b=Index().refs[(origin,slot)]
    return begin(LEDGER,10,origin=origin,source_slot=slot,donor_sha=b.donor_sha256,source_pin=b.source_pin)

def accept(core,rom,seed):
    f=teaching_fixture(rom,seed,expected_sha=SEED_SHA,expected_save_generation=1)
    rows=[]
    for origin,slot in ((HNS_ID,616),(RR_ID,323)):
        t=ticket(origin,slot);n=NativeSession(core,rom,f)
        try:
            n.drive(BOOT);before=n.ram(PARTY,100)
            n.drive(SELECT+ ' '+LEARN);after=n.ram(PARTY,100)
            ledger,gen=settle_native(n,rom,t,LEDGER,10,before,completed=True)
            require(gen==11,'canonical generation')
            n.drive(SAVE);saved=n.flash();g,secs,bag=native(rom,saved)
            require(g==2 and (('machines',ITEM,1) in bag)==(t.policy=='reusable'),'native Save policy mismatch')
            require(saved[secs[1]+0x38:secs[1]+0x38+100]==after,'native learned party save mismatch')
            _,old,_=native(rom,f)
            require(all(saved[at:at+4096]==f[at:at+4096] for at in old.values()),'prior native bank changed')
        finally:n.close()
        cold=NativeSession(core,rom,saved)
        try:
            cold.drive(BOOT)
            require(cold.ram(PARTY,100)==after and cold.flash()==saved,'cold party/save mismatch')
            require(cold.ram(MACHINE_FIRST,4)==(PHYSICAL if t.policy=='reusable' else EMPTY),'cold TM policy mismatch')
        finally:cold.close()
        rows.append(dict(origin=origin,policy=t.policy,canonical_before=LEDGER,canonical_after=ledger,
            save_generation=g,save_sha=sha256(saved).hexdigest(),native_machine_rows=bag,native_party_sha=sha256(after).hexdigest(),
            prior_bank_unchanged=True,cold=True))
    t=ticket(HNS_ID,616);n=NativeSession(core,rom,f)
    try:
        n.drive(BOOT);before=n.ram(PARTY,100)
        n.drive(SELECT+' b8 -100 b8 -180')
        ledger,gen=settle_native(n,rom,t,LEDGER,10,before,completed=False)
        require(ledger==LEDGER and gen==11 and n.flash()==f,'cancel mutated entitlement or Flash')
    finally:n.close()
    return dict(schema='xgba-tm-acquired-policy-r96',fixture_seed_sha=SEED_SHA,fixture_sha=sha256(f).hexdigest(),
        rr_donor_sha=sha256(rom).hexdigest(),rows=rows,native_cancel_unchanged=True,
        transaction_gate_only=True,resident_transfer=False,original_rr_cartridge_unmodified=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('core','rom','seed'):p.add_argument(name,type=Path)
    a=p.parse_args();print(json.dumps(accept(a.core,a.rom.read_bytes(),a.seed.read_bytes()),indent=2))
