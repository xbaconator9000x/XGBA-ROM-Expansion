"""Owner-private exact R67 foreign species battle and post-battle inverse.

No donor or raw party record is distributed. The actual rival and wild route
witness are separate from a controlled, disposable non-Ghost damage fixture.
"""
import argparse,struct
from pathlib import Path
from xgba_ghost_foreign_cyndaquil import *

BIND='d927cc661dfe1aae8f2a0831b7d632797700e9ad4a6be2177d25056cbf01f4a5'
R67_GHOST_SAVE='8ca1eea453bc85f1cd6db132a3000012d2e68b163dc8e71948a3908f60830fe9'
LAB_ORIG='a018123339c6b914097289b30a4598a0bc833e0bc922ed9ba5926922daed2104'
LAB_SEED='4e22e78961398de0fe784aa808807f81e1da92cc505987e5c2f5c4a3dbdd2a23'
RIVAL_SAVE='a745928422ca7a4d78029336c48e0d0490e2d2282714f4c9bd8f0ee2f0e5dff1'
ROUTE_SAVE='124bd050453a1aadf3c5c578d58f208c1ae2c093b2fd006be96505b8d9bc7ca1'
ANIM='c630efd2e8e26f60c3cbd3a131ec996b1046ac28586c9d4e52df42f18cc2404e'
DAMAGE='97fa145d77a8244687d2bab55f9526160ddc89161348da3ea434a624d991a236'
FR_STOCK='3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac'

def stage_lab(native,transferred):
    check(digest(native)==LAB_ORIG and digest(transferred)==R67_GHOST_SAVE,'exact owner private native lab/return required')
    _,s=checked_sections(native,FR_LAYOUT);q=s[1];a=partida(native,FR_LAYOUT)[1];b=partida(transferred,FR_LAYOUT)[1]
    check(len(a)==1 and len(b)==2 and a[0]==b[0],'native existing Rowlet drift')
    o=bytearray(native);o[q+0x9c:q+0x100]=b[1];struct.pack_into('<I',o,q+0x34,2)
    put16(o,q+0xff6,checksum(o[q:q+FR_LAYOUT[1][1]]));checked_sections(o,FR_LAYOUT)
    check(digest(o)==LAB_SEED,'private staged lab digest drift')
    return bytes(o)

def battle_animation(candidate,stock):
    check(digest(candidate)==BIND and digest(stock)==FR_STOCK,'exact private native animation donors required')
    # The already-present native Ghost Startle animation points to the same
    # 62-byte script as the exact authorized stock FR Tackle animation.
    check(u32(stock,0x725d0)==BASE+0x1c68f4 and u32(stock,0x1c68f4+33*4)==BASE+0x1c7492,'stock Tackle anchor drift')
    check(candidate[0x1c7492:0x1c74d0]==stock[0x1c7492:0x1c74d0] and u32(candidate,0x90336c+33*4)==BASE+0x1c7492,'native identical anim drift')
    check(u32(candidate,0x90336c+MOVE*4)==BASE+0x1c6f34,'unreviewed move animation slot')
    o=bytearray(candidate);struct.pack_into('<I',o,0x90336c+MOVE*4,BASE+0x1c7492)
    check(digest(o)==ANIM,'battle animation candidate digest drift');return bytes(o)

def controlled_damage(candidate):
    check(digest(candidate)==ANIM,'exact native animation candidate required')
    # All natural Route 1 encounters in the exact Ghost donor have Ghost
    # typing. Substitute only the two identical native Greavard Lv3 rows
    # found in the baseline encounter, never change levels/rates/mechanics.
    check(u32(candidate,0x13007d0)==BASE+0x3c8e90 and u32(candidate,0x3c8e94)==BASE+0x3c8e60,'native route table drift')
    o=bytearray(candidate)
    for i in (0,3):
        at=0x3c8e60+i*4
        check(struct.unpack_from('<BBH',candidate,at)==(3,3,19),'controlled native encounter drift')
        put16(o,at+2,222)
    check(digest(o)==DAMAGE,'controlled disposable fixture digest drift');return bytes(o)

def changed_party(rrsave,ghostsave,ghost,rr):
    check(digest(rrsave)==R65_SAVE and digest(ghostsave)==RIVAL_SAVE,'exact native post-rival witness required')
    check(digest(ghost)==SOURCE and digest(rr)==RR_SHA,'exact donor growth tables required')
    _,a=partida(rrsave,RR_LAYOUT);gen,b=partida(ghostsave,FR_LAYOUT)
    check(gen==3 and len(a)==len(b)==2,'native post-battle party count/generation')
    incoming={u32(c,0):c for c in a};out=[]
    # Order follows the real native Party switch before the rival.
    for now in b:
        pid,ot,parts=unpack_record(now);old=incoming.get(pid)
        check(old is not None and u32(old,4)==ot,'unknown changed origin identity')
        g,ab,e,m=(parts[k] for k in 'GAEM');q=bytearray(old)
        species=u16(g,0);xp=u32(g,4);level=now[84]
        if species==SLOT:
            check(u16(old,32)==155 and u16(old,34)==139 and u16(g,2)==0 and (xp,level)==(186,6),'unexpected Cyndaquil battle delta')
            check(g[9]==54 and ab[:8]==struct.pack('<4H',MOVE,43,0,0) and ab[8:10]==bytes([35,30]),'native Cyndaquil moves/friendship drift')
            check(e==old[56:68] and m[4:]==old[72:80] and now[:28]==old[:28],'native Cyndaquil original identity/IV/EV drift')
            # XP progress from the *current* level threshold: both engines
            # start lv6 at 179 and lv7 at 236. Progress seven maps exactly.
            source_range=struct.unpack_from('<2I',rr,0x1155d4c+6*4)
            target_range=struct.unpack_from('<2I',ghost,0x253ae4+3*404+6*4)
            check(source_range==target_range==(179,236) and 179<=xp<236,'unreviewed growth interval')
            put16(q,34,0);q[41]=g[9]
        elif species==1:
            check(u16(old,32)==252 and u16(g,2)==0 and (xp,level)==(169,5),'unexpected Rowlet battle delta')
            check(g[9]==70 and ab[:8]==struct.pack('<4H',33,45,0,0) and ab[8:10]==bytes([35,40]),'native Rowlet moves/friendship drift')
            check(e==old[56:68] and m[4:8]==struct.pack('<I',0x80000000),'native Rowlet origin IV/ability drift')
            # The foreign Rowlet's RR native copied species growth class 3
            # uses RR threshold134 vs Ghost135; level-5 progress34 maps 168.
            source_range=struct.unpack_from('<2I',rr,0x1155d4c+5*4)
            target_range=struct.unpack_from('<2I',ghost,0x253ae4+3*404+5*4)
            check(source_range==(134,179) and target_range==(135,179),'Rowlet growth interval drift')
            xp=source_range[0]+xp-target_range[0]
            check(source_range[0]<=xp<source_range[1],'Rowlet growth projection overflow')
        else:raise ValueError('foreign binding not reviewed')
        struct.pack_into('<I',q,36,xp);q[52:54]=ab[8:10];q[80:]=now[80:]
        # Preserve origin species, native move IDs, original ball/location,
        # original identity and all source-specific metadata; do not copy the
        # destination trade marker or phantom PP for empty slots.
        out.append(bytes(q))
    check(len({u32(c,0) for c in out})==2,'native duplicate identity')
    _,s=checked_sections(rrsave,RR_LAYOUT);q=s[1];o=bytearray(rrsave)
    o[q+0x38:q+0x100]=b''.join(out)
    put16(o,q+0xff6,checksum(o[q:q+RR_LAYOUT[1][1]]));checked_sections(o,RR_LAYOUT)
    return bytes(o)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('lab','animation','damage','inverse'));p.add_argument('inputs',nargs='+',type=Path);a=p.parse_args()
    fn={'lab':stage_lab,'animation':battle_animation,'damage':controlled_damage,'inverse':changed_party}[a.mode]
    data=fn(*(q.read_bytes() for q in a.inputs[:-1]))
    with private_create(a.inputs[-1]) as f:f.write(data)
    print(digest(data))
