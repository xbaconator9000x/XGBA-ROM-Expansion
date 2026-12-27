"""Exact Ghost Grey 1.0.5 native-disabled EV policy for portable Kanto cards.

Ghost's own school notebook explains the removal of EV/IV gameplay. Actual
ordinary R84 Save receipts show an imported nonzero EV vector arrives intact,
then becomes zero after native gameplay. Preserve an incoming EV vector in
canonical custody across that engine, never re-enable local EV gameplay.
Only unchanged or fully cleared EVs are supported. Unexpected nonzero
mutations are rejected, not mistaken for disabled-attribute housekeeping.
"""
import struct
from xgba_tardis_party import unpack_record,pack_record,u16,u32,put16
from xgba_foreign_ghost_rowlet_pages import check,digest

GHOST_SHA='2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c'
NOTEBOOK=(0x15a4ec0,0x15a4fb2,'f11c293d7c66fd4430d362ee2765c08e7e26a2c7494b79967bf414c681924d0f')
# Native destination ROM and three-context native adapters already pin the
# exact Ghost variants; this policy is not enabled for other engines.
BASE={1:(45,49,49,45,65,65),7:(44,48,65,43,50,64)}

def verify_origin_game(rom):
    a,b,sha=NOTEBOOK
    check(digest(rom)==GHOST_SHA and digest(rom[a:b])==sha,'unreviewed disabled-EV source')
    return True

def stats(raw,evs):
    pid,_,p=unpack_record(raw)
    species=u16(p['G'],0);lv=raw[84]
    check(species in BASE and 5<=lv<=100 and len(evs)==6,'unreviewed portable EV stat profile')
    check(all(0<=v<=255 for v in evs) and sum(evs)<=510,'unreviewed portable EV capacity')
    ivs=[(u32(p['M'],4)>>(5*i))&31 for i in range(6)]
    vals=[((base*2+iv+ev//4)*lv)//100 for base,iv,ev in zip(BASE[species],ivs,evs)]
    vals[0]+=lv+10
    nature=pid%25;up,down=divmod(nature,5)
    for i in range(5):
        vals[i+1]+=5
        if up!=down and i==up:vals[i+1]=vals[i+1]*110//100
        if up!=down and i==down:vals[i+1]=vals[i+1]*90//100
    return tuple(vals)

def reconcile(original,observed):
    """Return exact canonical post-Ghost record, plus explicit EV receipt.

    Both inputs are classic canonical records verified by the species adapter.
    Recalculate classic stats only from an exact native zero-EV stat witness,
    retaining HP deficit (or fainted 0 HP). Unsupported stat/EV changes refuse.
    """
    op=unpack_record(original);np=unpack_record(observed)
    check(op[:2]==np[:2] and op[2]['M']==np[2]['M'],'native identity/IV drift')
    prior=op[2]['E'][:6];actual=np[2]['E'][:6]
    check(sum(prior)<=510 and sum(actual)<=510,'unreviewed EV capacity')
    receipt=dict(policy='ghost-grey-1.0.5-disabled-ev',origin=list(prior),observed=list(actual),canonical=list(prior))
    if prior==actual:return observed,receipt
    check(actual==bytes(6),'unreviewed nonzero Ghost EV mutation')
    check(struct.unpack_from('<6H',observed,88)==stats(observed,actual),
          'native zero-EV stats do not match reviewed original stat profile')
    tail=bytearray(observed[80:]);oldhp=u16(observed,86);oldmax=u16(observed,88)
    result=stats(observed,prior);deficit=oldmax-oldhp
    check(0<=deficit<=oldmax and (not oldhp or result[0]>deficit),'unreviewed native HP deficit')
    put16(tail,6,0 if oldhp==0 else result[0]-deficit)
    struct.pack_into('<6H',tail,8,*result)
    canonical=pack_record(observed[:32],{**np[2],'E':prior+np[2]['E'][6:]},tail)
    check(unpack_record(canonical)[:2]==op[:2],'EV escrow roundtrip identity')
    return canonical,receipt
