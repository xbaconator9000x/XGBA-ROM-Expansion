"""Silent private native R97 reverse acceptance. Receipts only, no exports."""
import argparse,json
from pathlib import Path
from xgba_tm_acquired_reverse import *
from xgba_rr_held_xp_battle import NativeSession
from xgba_item_compatibility import Index
from xgba_tardis_hoenn_party import (write_pocket,check_crc,check_changes,HNS_TM,
    HNS_PARTY,HNS_PARTY_COUNT,EXPECTED_TABLE,HNS_SHA)
BOOT='-1000 s8 -100 a8 -200 s8 -100 a8 -180'
SELECT='s8 -80 d8 -30 a8 -150 r8 -100 r8 -100'
LEARN=' '.join(['a8 -180']*11)
SAVE='d1 -60 d1 -60 a1 -150 a1 -150 a1 -150 -6000 a1 -150 -10000 a1 -150'
LEDGER=((SEMANTIC,'reusable',1),(SEMANTIC,'single-use',2))
HNS_SEED='47ed04f66c053a279a3df4056224ecfb30fee3ef2368a269cc187bc6c14f2adf'
EE_DEBUG_SEED='aaa0b59efa8f207d46aa9e5e74887828e8f31d119e8971c0149d8d98cca72942'

def fixtures(hns,ee):
    require(digest(hns)==HNS_SEED and digest(ee)==EE_DEBUG_SEED,'unreviewed private source seed')
    hg,hs=checked_sections(hns,EXPECTED_TABLE);eg,es=checked_sections(ee,EE_LAYOUT)
    require(hg==4 and eg==1 and hns[hs[1]+HNS_PARTY_COUNT]==1 and ee[es[1]+EE_PARTY_COUNT]==6,'unexpected ordinary party')
    require(not pocket(hns,hs,HNS_TM) and not pocket(ee,es,EE_TM),'fixture TM pockets must be empty')
    old=hns[hs[1]+HNS_PARTY:hs[1]+HNS_PARTY+100];decode(old,True)
    h=bytearray(hns);allow=write_pocket(h,hs,HNS_TM,((TM_ID,1),));check_crc(h,hs,EXPECTED_TABLE,[1]);check_changes(hns,h,allow,hs,[1])
    e=bytearray(ee);b=es[1];e[b+EE_PARTY_COUNT]=1;e[b+EE_PARTY:b+EE_PARTY+600]=old+bytes(500)
    allow={b+EE_PARTY_COUNT,*range(b+EE_PARTY,b+EE_PARTY+600)}
    allow|=write_pocket(e,es,EE_TM,((TM_ID,1),));check_crc(e,es,EE_LAYOUT,[1]);check_changes(ee,e,allow,es,[1])
    return bytes(h),bytes(e)

def ticket(origin,slot):
    b=Index().refs[(origin,slot)]
    return begin(LEDGER,10,origin=origin,source_slot=slot,donor_sha=b.donor_sha256,source_pin=b.source_pin)

def accept(core,rom,f):
    rows=[]
    for origin,slot in ((RR_ID,323),(EE_ID,616)):
        t=ticket(origin,slot);n=NativeSession(core,rom,f)
        try:
            n.drive(BOOT);before=n.ram(EE_PARTY_RAM,100)
            require(live_pocket(n,rom)[2]==((TM_ID,1),),'native projected TM missing')
            n.drive(SELECT+' '+LEARN);after=n.ram(EE_PARTY_RAM,100)
            require(live_pocket(n,rom)[2]==(),'native EE did not consume projected TM')
            ledger,gen=settle_native_reverse(n,rom,t,LEDGER,10,before,completed=True)
            require(gen==11,'canonical generation')
            n.drive(SAVE);saved=n.flash();g,s=checked_sections(saved,EE_LAYOUT)
            want=((TM_ID,1),) if t.policy=='reusable' else ()
            require(g==2 and pocket(saved,s,EE_TM)==want,'native Save policy mismatch')
            require(saved[s[1]+EE_PARTY:s[1]+EE_PARTY+100]==after,'native party Save mismatch')
            _,old=checked_sections(f,EE_LAYOUT)
            require(all(saved[at:at+4096]==f[at:at+4096] for at in old.values()),'prior valid bank changed')
        finally:n.close()
        cold=NativeSession(core,rom,saved)
        try:
            cold.drive(BOOT)
            require(cold.ram(EE_PARTY_RAM,100)==after and live_pocket(cold,rom)[2]==want and cold.flash()==saved,'cold Continue mismatch')
        finally:cold.close()
        rows.append(dict(origin=origin,policy=t.policy,ledger_before=LEDGER,ledger_after=ledger,
            native_consumed_before_gate=True,saved_rows=want,generation=g,save_sha=digest(saved),party_sha=digest(after),prior_bank_unchanged=True,cold=True))
    t=ticket(RR_ID,323);n=NativeSession(core,rom,f)
    try:
        n.drive(BOOT);before=n.ram(EE_PARTY_RAM,100)
        n.drive(SELECT+' '+' '.join(['a8 -180']*7)+' b8 -150 b8 -150')
        result,gen=settle_native_reverse(n,rom,t,LEDGER,10,before,completed=False)
        require(result==LEDGER and gen==11 and n.flash()==f,'native cancel changed ownership or Flash')
    finally:n.close()
    return rows

def hns_audit(core,rom,seed):
    require(digest(rom)==HNS_SHA,'wrong exact H&S original')
    boot='-1500 s8 -90 a8 -180'
    seq='s8 -90 d8 -30 a8 -150 r8 -100 r8 -100 r8 -100 a8 -80 a8 -80 a8 -80 a8 -100 a8 -150 a8 -180 a8 -180 a8 -180 b8 -100 b8 -100 b8 -200'
    save='s8 -100 d8 -60 d8 -60 d8 -60 a8 -120 a8 -120 a8 -1200 a8 -150'
    n=NativeSession(core,rom,seed)
    try:
        n.drive(boot);before=n.ram(0x02034764,100)
        n.drive(seq);after=n.ram(0x02034764,100)
        require(after==expected_learn(before,friendship_gain=2),'H&S native learning result differs')
        n.drive(save);v=n.flash();g,s=checked_sections(v,EXPECTED_TABLE)
        require(g==5 and pocket(v,s,HNS_TM)==((TM_ID,1),),'H&S native TM35 expected reusable')
        require(v[s[1]+HNS_PARTY:s[1]+HNS_PARTY+100]==after,'H&S native saved mon mismatch')
    finally:n.close()
    cold=NativeSession(core,rom,v)
    try:
        cold.drive(boot);require(cold.ram(0x02034764,100)==after and cold.flash()==v,'H&S cold party/save mismatch')
        sb2,sb1=struct.unpack('<II',cold.ram(0x030041d4,8));k=u16(cold.ram(sb2+0xac,2),0)
        require(cold.ram(sb1+0xaa0,4)==struct.pack('<HH',TM_ID,k^1),'H&S cold TM35 row mismatch')
    finally:cold.close()
    return dict(origin=HNS_ID,donor_sha=digest(rom),native_slot=TM_ID,policy='reusable',native_move_id=MOVE,
        save_generation=g,save_sha=digest(v),cold=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('core','hns_rom','ee_rom','hns_seed','ee_debug_seed'):p.add_argument(name,type=Path)
    a=p.parse_args();h,e=fixtures(a.hns_seed.read_bytes(),a.ee_debug_seed.read_bytes())
    rows=accept(a.core,a.ee_rom.read_bytes(),e)
    hns=hns_audit(a.core,a.hns_rom.read_bytes(),h)
    print(json.dumps(dict(schema='xgba-tm-acquired-reverse-r97',ee_seed_sha=EE_DEBUG_SEED,hns_seed_sha=HNS_SEED,
        ee_staged_sha=digest(e),hns_staged_sha=digest(h),ee_donor_sha=EE_SHA,rows=rows,hns_audit=hns,
        native_cancel_unchanged=True,resident_transfer=False,simulated_acquisition_entitlement=True),indent=2))
