"""RR native-learned Flamethrower -> existing exact Ghost native move.

No equal-ID mapping is inferred: literal unique move name, independently
pinned native effect/power/type/accuracy/PP/chance/category and intact
destination animation are verified. RR engine-specific metadata stays in
the origin; destination native mechanics are not modified.
"""
import struct
from hashlib import sha256
from pathlib import Path
from xgba_tardis_rr_tm import verify_teach,MOVE_REF
from xgba_ghost_foreign_battle import ANIM,ROUTE_SAVE,SOURCE,RR_SHA,SLOT,MOVE as TACKLE
from xgba_tardis_party import checked_sections,FR_LAYOUT,pack_record,unpack_record,u16,u32,put16,checksum
from xgba_tardis_rr_party_witness import RR_LAYOUT
from xgba_shared_dex_rr import row

RR_TEACH='7188e966445c6b263c9b6efc6b3ce221fd35f5b29dad5301afd6f8704d4c8c72'
RR_TEACH_STAGED='6dd5d938e97eb6244070ee3db42ba7d45a522af1b6d14d98021adc045fb183f0'
RR_MOVE=53
GG_MOVE=53
GG_NAME=0x901800
GG_RECORD=0x900000
GG_ANIMATION=0x90336c
GG_REF='ghost-grey.1.0.5.move.0035'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(b):return sha256(b).hexdigest()

def mapping(ghost,rr,mounted):
    require(digest(ghost)==SOURCE and digest(rr)==RR_SHA and digest(mounted)==ANIM,'exact RR/Ghost donor and native foreign-slot build required')
    rrname=row(rr,0x10eeedc,RR_MOVE,17)
    rrdata=row(rr,0x11521d0,RR_MOVE,12)
    require(digest(rrname)=='c083dd5ec88352f4d487dbaea4405b543a0de09d73a0795c1ba7c0e4706e7b69' and digest(rrdata)=='4c87194f669531ba1a8d5635ee27684af8d4ff10c31275953ae681d98fe655ac','native learned move identity drift')
    # Search the actual Ghost native move-name registry (all 512 rows);
    # the unique match is independently verified, not assumed from RR ID.
    name=rrname.split(b'\xff')[0]
    matched=[i for i in range(1,512) if row(ghost,GG_NAME,i,13).split(b'\xff')[0]==name]
    require(matched==[GG_MOVE],'Ghost native move name absent or ambiguous')
    for addr,n,expected in ((GG_NAME+GG_MOVE*13,13,'9fe9c226ee7efcb2d2fa59ff1e90efb444cb24894a9a5029a2673f42dde813a8'),
                        (GG_RECORD+GG_MOVE*12,12,'24f463a6fad19f5ba5de05b83e0657aee30fcb8109ceb6dd075beeb2808f0017'),
                        (GG_ANIMATION+GG_MOVE*4,4,'c2b66cbc97f633115bd94da8dd610a7765201ba812fef43090e42b10f2adb400'),
                        (0x1cfa15,128,'0d5cd698b80ba1b7cdf232f690677140e306409384b055dbc773166b7be4c65f')):
        require(digest(ghost[addr:addr+n])==expected and mounted[addr:addr+n]==ghost[addr:addr+n],'Ghost native action table or animation changed')
    gd=row(ghost,GG_RECORD,GG_MOVE,12)
    require(rrdata[:9]==gd[:9] and rrdata[10:]==gd[10:] and rrdata[9]==0xaf and gd[9]==0,'native move mechanics differ beyond reviewed engine metadata')
    require(gd[:6]==bytes((4,90,10,100,15,10)) and gd[10]==1,'native effect/power/type/accuracy/PP/secondary/category drift')
    return dict(source=MOVE_REF,destination=GG_REF,native_source=RR_MOVE,native_destination=GG_MOVE,
                effect=4,power=90,type_native=10,accuracy=100,pp=15,secondary_chance=10,category='special',
                source_engine_byte9=175,destination_engine_byte9=0)

def cards(raw,layout):
    g,s=checked_sections(raw,layout);b=s[1]
    require(u32(raw,b+0x34)==2,'native reviewed two-record party required')
    return g,s,tuple(raw[b+0x38+i*100:b+0x38+(i+1)*100] for i in range(6))
def verify_origin(ghost,rr,mounted,rrstaged,rrtrained):
    bind=mapping(ghost,rr,mounted)
    require(digest(rrstaged)==RR_TEACH_STAGED and digest(rrtrained)==RR_TEACH,'exact R75 original native taught record required')
    proof=verify_teach(rr,rrstaged,rrtrained)
    require(proof['learned_move_ref']==bind['source'] and proof['native_move_id']==RR_MOVE and proof['pp']==15,'RR teaching provenance drift')
    return bind

def stage(ghost,rr,mounted,rrstaged,rrtrained,route):
    """Private checkpoint projection of actual learned slot, no earned XP edit."""
    bind=verify_origin(ghost,rr,mounted,rrstaged,rrtrained)
    require(digest(route)==ROUTE_SAVE,'exact ordinary Ghost Route1 native checkpoint required')
    gg,sec,gcards=cards(route,FR_LAYOUT);rg,_,rcards=cards(rrtrained,RR_LAYOUT)
    source=rcards[0];target=gcards[0]
    pid,ot,p=unpack_record(target);a=p['A'];grow=p['G']
    require(struct.unpack_from('<II',source)==(pid,ot) and u16(source,32)==155 and u16(grow,0)==SLOT,'Cyndaquil canonical/native identity mismatch')
    require(u32(source,36)==u32(grow,4)==186 and source[84]==target[84]==6 and source[41]==grow[9]==55,'unreviewed XP, level or friendship difference')
    require(u16(source,34)==u16(grow,2)==0 and source[:28]==target[:28] and source[80:]==target[80:] and source[56:68]==p['E'] and source[72:80]==p['M'][4:12],'native held, stat, original identity or IV/EV mismatch')
    require(struct.unpack_from('<4H',source,44)==(33,43,RR_MOVE,0) and struct.unpack_from('<4H',a)==(TACKLE,43,0,0) and a[8:10]==source[52:54]==bytes((35,30)),'unreviewed previous move data')
    # The remaining Ghost record is the authentic destination representation,
    # including its native Blaze selector, origin trade marker and metadata.
    attack=bytearray(a);put16(attack,4,GG_MOVE);attack[10]=source[54]
    now=pack_record(target[:32],{**p,'A':bytes(attack)},target[80:])
    b=sec[1];out=bytearray(route);out[b+0x38:b+0x9c]=now
    put16(out,b+0xff6,checksum(out[b:b+FR_LAYOUT[1][1]]))
    ng,ns,ncards=cards(out,FR_LAYOUT);require((ng,ns)==(gg,sec) and ncards[1:]==gcards[1:],'native party/checkpoint changed unexpectedly')
    _,_,read=unpack_record(ncards[0]);require(read=={**p,'A':bytes(attack)},'learned native record readback')
    require(all(x==y or b+0x38<=i<b+0x9c or b+0xff6<=i<b+0xff8 for i,(x,y) in enumerate(zip(route,out))),'move projection escaped approved record')
    return bytes(out)

BATTLE_RAM=0x23be4
GG_PARTY=0x24284
NATIVE_SAVE='4b754589e4fab2b65af219247e21cd0eaa407382f7729af17869cd5f345134fe'

def verify_battle(before,after):
    """Check actual battle RAM observed from native Fight/Flamethrower."""
    require(len(before)==len(after)==0x40000,'full native EWRAM required')
    def rowx(r,i):return r[BATTLE_RAM+i*88:BATTLE_RAM+(i+1)*88]
    a,b=rowx(before,0),rowx(after,0);x,y=rowx(before,1),rowx(after,1)
    require(u16(a,0)==u16(b,0)==SLOT and a[32:35]==b[32:35]==bytes((66,10,10)),'native foreign species/ability/type not retained')
    require(struct.unpack_from('<4H',a,12)==struct.unpack_from('<4H',b,12)==(TACKLE,43,GG_MOVE,0),'native battle moves changed')
    require(a[:36]==b[:36] and a[37:38]==b[37:38] and a[39:]==b[39:] and a[36]==b[36]==35 and a[38]==15 and b[38]==14,'native battle PP or player card drift')
    require(u16(a,40)==u16(b,40)==22 and u16(a,46)==u16(b,46)==0,'native player HP/held drift')
    require(u16(x,0)==u16(y,0)==19 and x[42]==y[42]==3 and u16(x,40)==16 and u16(y,40)==0,'actual natural Greavard knockout not witnessed')
    return dict(species=SLOT,opponent_species=19,opponent_level=3,opponent_hp_before=16,opponent_hp_after=0,pp_before=15,pp_after=14)

def verify_native_save(ghost,rr,mounted,rrstaged,rrtrained,route,after,before_ram,after_ram,cold):
    """Verify the actual normal Save and independent cold native Party readback."""
    staged=stage(ghost,rr,mounted,rrstaged,rrtrained,route)
    receipt=verify_battle(before_ram,after_ram)
    require(digest(after)==NATIVE_SAVE,'exact ordinary native post-fight Save required')
    g,_,a=cards(staged,FR_LAYOUT);ng,_,b=cards(after,FR_LAYOUT)
    require((g,ng)==(4,5) and a[1:]==b[1:],'native Save generation or unrelated party changed')
    p=unpack_record(a[0])[2];q=unpack_record(b[0])[2]
    grow=bytearray(p['G']);struct.pack_into('<I',grow,4,222)
    attack=bytearray(p['A']);attack[10]=14
    require(b[0][:28]==a[0][:28] and b[0][80:]==a[0][80:] and q=={**p,'G':bytes(grow),'A':bytes(attack)},'native post-battle card delta unreviewed')
    require(len(cold)==0x40000 and cold[GG_PARTY:GG_PARTY+600]==b''.join(b),'cold native party mismatch')
    return {**receipt,'native_save_generation':ng,'xp_before':186,'xp_after':222,'unchanged_other_records':5}

def return_project(ghost,rr,mounted,rrstaged,rrtrained,route,after,before_ram,after_ram,cold):
    """Return only observed earned XP and PP to the origin's exact native card."""
    verify_native_save(ghost,rr,mounted,rrstaged,rrtrained,route,after,before_ram,after_ram,cold)
    require(struct.unpack_from('<2I',rr,0x1155d4c+6*4)==struct.unpack_from('<2I',ghost,0x253ae4+3*404+6*4)==(179,236),'native level 6 growth interval no longer identical')
    g,s,a=cards(rrtrained,RR_LAYOUT);p=bytearray(a[0]);struct.pack_into('<I',p,36,222);p[54]=14
    b=s[1];out=bytearray(rrtrained);out[b+0x38:b+0x9c]=p
    put16(out,b+0xff6,checksum(out[b:b+RR_LAYOUT[1][1]]))
    ng,ns,n=cards(out,RR_LAYOUT)
    require((ng,ns)==(g,s) and n==(bytes(p),*a[1:]),'origin native return readback drift')
    require(all(x==y or b+0x38<=i<b+0x9c or b+0xff6<=i<b+0xff8 for i,(x,y) in enumerate(zip(rrtrained,out))),'origin return escaped reviewed card')
    return bytes(out)
