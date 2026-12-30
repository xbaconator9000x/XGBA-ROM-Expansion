"""R158 isolated native H&S codec review, not primary owner publication."""
from xgba_primary_ghost_ball_toss import *
from xgba_shared_pc_live import _slices, BASE

BAD_SEED='2af18ecccd419709f10cc7a4257dc6145ec1e74d24d1e22cb41ed182b59bec82'
BAD_COLD='72c0299693b774941e80f5ad87ff3729571a8ac43b0b350c60ae187bd4a7d22f'
SEED='aaa2bfdfdc8494863268e1e7f173266f440d81985c580e3fa2544e058fa6c599'
COLD='d10a2fa451fb387f0bf1d1bb0001a4b52c0e70035870c8fdcc78b73eca498ebb'
CARD='1451a16fe044609e99fa1ef29ee5a44662fc1ae4384fdb0cf338dcd6249f88a6'

def prepare_diagnostic(o,*,stale_hp_cache=False):
    require(type(o)==PrimaryGhostBallToss,'exact primary R157 owner required')
    s,fl,sha,bag=o.recover_joint()
    require((sha,s.active,s.generation,bag.shared)==(GEN68,GG,68,BALLS_NINE),'exact immutable gen68 required')
    b=o.bindings[0];r=b.revision(o.quilava_revision);prev=next(v for v in b.revisions if b.rank(v.number)==66)
    q=with_friendship_ghost(prev.view(HNS).parties[0],67)
    require(b.rank(r.number)==67 and r.canonical==with_friendship_rr(prev.canonical,67) and r.view(GG).parties[0]==with_friendship_ghost(prev.view(GG).parties[0],67) and all(v.world!=HNS for v in r.views),'Quilava exact reviewed friendship delta required')
    b=replace(b,revisions=tuple(replace(v,views=(*v.views,View(HNS,(q,),None))) if v.number==r.number else v for v in b.revisions))
    sp=o.spiritile;old=sp.revision(4);new=sp.revision(5)
    healed=bytearray(old.view(HNS).parties[0]);require(healed[86]==14 and u16(healed,88)==19 and u16(healed,30)==5 and new.canonical==observed_ghost_withdrawal_hp(old.canonical,new.canonical) and all(v.world!=HNS for v in new.views),'exact canonical native heal/derived H&S hpLost required')
    # H&S BoxPokemon.hpLost stores maxHP-currentHP (14 bits); the native
    # cold engine recomputes it on active-card load. Retain upper flags.
    healed[86]=19
    if not stale_hp_cache:healed[30]=0
    healed=bytes(healed)
    require(stale_hp_cache or digest(healed)==CARD,'exact reviewed healed H&S card required')
    sp=replace(sp,revisions=tuple(replace(v,views=(*v.views,View(HNS,(healed,),None))) if v.number==5 else v for v in sp.revisions))
    bindings=(b,*o.bindings[1:-1],sp);h=o.carts[HNS];p=o.profiles[HNS].native;before=read(p,h.original,fl[HNS]);pro=make(HNS,s.generation,s.boxes,s.entries,bindings,s.caches)
    st=stage_native(pro,p,0,bindings,h.original,before);after=read(p,h.original,st.staged);out=commit_page(pro,p,st,bindings,h.original,before,after)
    require(after.party==(q,o.starter.revision(8).view(HNS).parties[0],healed) and after.boxed==before.boxed[1:] and out.entries==s.entries and not st.window.escrow and after.storage[:4]==before.storage[:4] and after.storage[84:]==before.storage[84:] and after.storage[4:84]==bytes(80) and bag_capture(h.original,before.flash)==bag_capture(h.original,after.flash),'isolated destination changed unrelated custody')
    require(digest(after.flash)==(BAD_SEED if stale_hp_cache else SEED) and o.recover_joint()[2]==GEN68,'isolated seed or immutable owner drift')
    return bindings,h,after,healed

def verify_diagnostic(o,bad,cold):
    require((digest(bad),digest(cold))==(BAD_COLD,COLD),'exact native two cold receipts required')
    # Confirm rejected native alias discrepancy rather than blessing a seed
    # solely because its offline checks pass.
    _,_,wrong,_=prepare_diagnostic(o,stale_hp_cache=True)
    require(flash(bad)==wrong.flash,'actual initial diagnostic source differs')
    sb,s2,pc,_=o.scoped_hns_aliases(wrong.flash,bad);verify_live(o.trainer,HNS,wrong.flash,bad[:RAM],s2);aliases=hns_aliases(sb,pc)
    for address,raw in _slices(wrong,aliases):
        actual=bad[address-BASE:address-BASE+len(raw)]
        delta=tuple((i,a,b) for i,(a,b) in enumerate(zip(raw,actual)) if a!=b)
        require(delta==(((230,5,0),) if address==aliases.native_party else ()), 'unreviewed native H&S codec mutation')
    bindings,_,good,card=prepare_diagnostic(o)
    require(flash(cold)==good.flash,'actual corrected diagnostic source differs')
    sb,s2,pc,_=o.scoped_hns_aliases(good.flash,cold);verify_live(o.trainer,HNS,good.flash,cold[:RAM],s2)
    require(not plan(good,good,hns_aliases(sb,pc),cold[:RAM]).changes and u16(card,86)==u16(card,88)==19 and unpack_record(card)[2]['A'][8]==31 and o.recover_joint()[2]==GEN68,'actual corrected H&S codec must preserve all aliases, HP/PP and primary owner')
    return bindings
