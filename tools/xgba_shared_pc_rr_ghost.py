"""Opt-in reviewed RR/Ghost PC profile for exact native R73–R76 custody.

Only these origin records/revisions are registered; the generic ledger can
accept new independently verified encodings without changing its transaction
rules. RR first native box is supported; unreviewed extra slots must be empty.
"""
from xgba_shared_pc_ledger import *
from xgba_foreign_rowlet_pc import (R73_RR,R71_GHOST,R74_WITHDRAW,R75_MOVE,RR_LAYOUT,FR_LAYOUT,SOURCE,RR_SHA,capture_custody,partida,encode_reviewed_rr_box)
from xgba_rr_boxed_save_guard import require_boxed_departure
from xgba_tardis_party import unpack_record,pack_record

RR='radical-red';GG='ghost-grey'
FINAL='7cfffa5ef5e38d2ecae63263587e848fa1378bfdbaa19abf7034f0913b006152'

def validate_gg(rom,raw):
    require(digest(rom)==SOURCE and len(rom)==32<<20,'exact Ghost donor required')
    checked_sections(raw,FR_LAYOUT)

def profiles():
    return {RR:Profile(RR,RR_LAYOUT,58,30,33064,require_boxed_departure),GG:Profile(GG,FR_LAYOUT,80,420,33604,validate_gg)}

def bindings(prior,settled,ghost_prior,rr_rom,ghost_rom,rr_withdrawn=None,ghost_final=None):
    require(digest(settled)==R75_MOVE,'exact settled origin bootstrap required')
    capture=capture_custody(prior,settled,ghost_prior,ghost_rom,rr_rom)
    rrq,rrr=partida(prior,RR_LAYOUT)[1];ggq,ggr=partida(ghost_prior,FR_LAYOUT)[1]
    require(uid(rrq)==uid(ggq) and uid(rrr)==uid(ggr),'origin binding identity drift')
    rr_variants=(rrr,)
    if rr_withdrawn is not None:
        require(digest(rr_withdrawn)==R74_WITHDRAW,'unreviewed native RR withdrawn card')
        rq,rr2=partida(rr_withdrawn,RR_LAYOUT)[1]
        require(rq==rrq and [(i,a,b) for i,(a,b) in enumerate(zip(rrr,rr2)) if a!=b]==[(54,0,35),(55,0,35),(79,0,128)],'native RR unused field normalization drift')
        rr_variants+=(rr2,)
    r=Binding(uid(ggr),GG,capture['canonical_id'],(Revision(0,ggr,(View(RR,rr_variants,bytes.fromhex(capture['rr_box_record'])),View(GG,(ggr,),ggr[:80]))),))
    revisions=[Revision(0,rrq,(View(RR,(rrq,),None),View(GG,(ggq,),None)))]
    if ghost_final is not None:
        require(digest(ghost_final)==FINAL,'unreviewed Ghost native progressed save')
        newq,newr=partida(ghost_final,FR_LAYOUT)[1];require(newr==ggr and newq[:28]==ggq[:28] and newq[80:]==ggq[80:],'native post-walk identity drift')
        _,_,old=unpack_record(ggq);_,_,new=unpack_record(newq)
        require(new['G'][9]==old['G'][9]+2,'native friendship progression drift');old['G']=old['G'][:9]+new['G'][9:10]+old['G'][10:]
        require(old==new and rrq[41]+2==new['G'][9],'unreviewed native mutable fields')
        q=bytearray(rrq);q[41]=new['G'][9];q=bytes(q)
        revisions.append(Revision(1,q,(View(RR,(q,),None),View(GG,(newq,),None))))
    q=Binding(uid(rrq),RR,'radical-red.4.1.species.009c',tuple(revisions))
    return (q,r)
