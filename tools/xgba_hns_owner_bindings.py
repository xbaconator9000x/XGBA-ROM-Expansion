"""R128 H&S native representations for the exact R127 owner revision zero.

Species 1 in Ghost Grey is the origin-specific Ghost Rowlet, never H&S's
ordinary Rowlet. RR Quilava is a separate reviewed common-species encoding.
Canonical cards remain unchanged. No unsupported revisions or items are
translated and no portal route is enabled here.
"""
from dataclasses import replace
import struct
from xgba_shared_pc_ledger import View, digest, require, uid
from xgba_tardis_party import unpack_record, pack_record, u16, u32, put16, put32
from xgba_shared_pc_hns_fr import HNS
from xgba_shared_pc_rr_ghost import GG, RR
from xgba_hns_foreign_rowlet import (PREPARED_CANDIDATE,CANDIDATE,SPECIES,MOVES,
                                    SLOT,MOVE_ID, verify_save, BASE)
from xgba_shared_dex_hns import text_at

ROWLET='e9b1efe2169d8aa7'
QUILAVA='16c5ee1caeb583ce'
ROWLET_SHA='d65dc1b8b5d6f77406742f9e509b7bfbb72349d989a7d88288fe572e33325dd0'
QUILAVA_SHA='07114b7010262b2c54364a6d84e197fd251f9ab119a522718382062d68986c3a'

def _checked_rom(rom):
    require(digest(rom) in (PREPARED_CANDIDATE,CANDIDATE),'exact reviewed native H&S foreign candidate required')
    require(u32(rom,0x1bc)==BASE+SPECIES,'H&S species registry drift')
    row=rom[SPECIES+SLOT*268:SPECIES+(SLOT+1)*268]
    require(row[:8]==bytes((45,49,49,45,65,65,13,8)) and struct.unpack_from('<3H',row,24)==(65,113,0),
            'foreign Rowlet stats or ability drift')
    q=rom[SPECIES+156*268:SPECIES+157*268]
    require(q[:8]==bytes((58,64,58,80,80,65,11,11)) and struct.unpack_from('<3H',q,24)==(66,0,18)
            and q[44:57].startswith(bytes.fromhex('cbcfc3c6bbd0bbff')),'native Quilava stats/name/Blaze drift')
    table=u32(rom,0x1cc)-BASE
    require(table!=MOVES,'foreign Startle registry not mounted')
    for i,name,pp in ((33,'cebbbdc5c6bfff',35),(43,'c6bfbfccff',30),(45,'c1ccc9d1c6ff',40)):
        r=rom[table+i*68:table+(i+1)*68]
        require(text_at(rom,u32(r,0))==name and r[14]==pp,'native common move semantics drift')
    a=rom[table+MOVE_ID*68:table+(MOVE_ID+1)*68]
    require(u16(a,8)==1 and u16(a,10)==0x1408 and u16(a,12)&127==95 and a[14]==35,'native Startle effect drift')

def _rowlet(card):
    require(digest(card)==ROWLET_SHA and uid(card)==ROWLET,'unreviewed Ghost Rowlet owner revision')
    _,_,b=unpack_record(card);g,a,e,m=(b[k] for k in 'GAEM')
    require(u16(g,0)==1 and u16(g,2)==0 and u32(g,4)==169 and u32(m,4)==0x80000000
            and u32(m,8)==0 and struct.unpack_from('<4H',a)==(33,45,0,0) and a[8:10]==bytes((35,40))
            and card[84]==5,'unreviewed Ghost Rowlet fields')
    q,aa,mm=bytearray(g),bytearray(a),bytearray(m)
    put16(q,0,SLOT|(13<<11));put16(q,10,1)
    put16(aa,0,MOVE_ID);aa[10:12]=bytes(2)
    mm[1]=0xd7;put16(mm,2,u16(mm,2)&~0x7800);put32(mm,4,u32(mm,4)&0x3fffffff);put32(mm,8,1<<29)
    h=bytearray(card[:32]);h[15:18]=b'\xff'*3;put16(h,30,u16(card,88)-u16(card,86))
    return pack_record(h,dict(G=bytes(q),A=bytes(aa),E=e,M=bytes(mm)),card[80:])

def _quilava(card):
    require(digest(card)==QUILAVA_SHA and uid(card)==QUILAVA,'unreviewed RR Quilava owner revision')
    g,a,e,m=(card[i:i+12] for i in (32,44,56,68))
    require(u16(g,0)==156 and u16(g,2)==0 and u32(g,4)==2535 and g[9]==59
            and struct.unpack_from('<4H',a)==(33,43,0,0) and a[8:10]==bytes((35,30))
            and card[84]==16 and not u32(m,4)>>30 and not u32(m,8),'unreviewed RR Quilava fields')
    q,aa,mm=bytearray(g),bytearray(a),bytearray(m)
    put16(q,0,156|(11<<11));put16(q,10,1);aa[10:12]=bytes(2)
    mm[1]=0xd7;put16(mm,2,u16(mm,2)&~0x7800)
    h=bytearray(card[:32]);h[15:18]=b'\xff'*3;put16(h,30,u16(card,88)-u16(card,86))
    return pack_record(h,dict(G=bytes(q),A=bytes(aa),E=e,M=bytes(mm)),card[80:])

def project_cards(rom,bindings,owner):
    """Compute exact private candidate cards, not active owner bindings."""
    _checked_rom(rom)
    require(owner.generation==16 and owner.active==RR and
            {e.identity for e in owner.entries}=={ROWLET,QUILAVA},'exact R127 owner roster required')
    by={b.identity:b for b in bindings}
    require(set(by)=={ROWLET,QUILAVA},'exact reviewed pair registry required')
    result={}
    for row in owner.entries:
        b=by[row.identity];r=b.revision(row.revision)
        require(row.revision==0 and r.canonical==row.canonical and
                (row.origin,row.species)==(b.origin,b.species),'owner revision/provenance differs')
        native=_rowlet(row.canonical) if row.identity==ROWLET else _quilava(row.canonical)
        require(uid(native)==row.identity,'H&S native identity drift')
        _,_,p=unpack_record(native)
        require(p['E']==unpack_record(r.view(GG).parties[0])[2]['E'],
                'H&S EV/condition parity differs')
        result[row.identity]=native
    return result

def verify_historical_rowlet(cards,staged,saved,cold,before,turn,growl):
    """Read existing actual R78 native battle/Save evidence; no retest claim."""
    from xgba_tardis_party import checked_sections, EXPECTED_TABLE, HNS_PARTY
    receipt=verify_save(staged,saved,cold,before,turn,growl)
    _,sec=checked_sections(staged,EXPECTED_TABLE);start=sec[1]+HNS_PARTY
    require(staged[start:start+100]==cards[ROWLET],'R127 Rowlet differs from prior native H&S battle')
    return receipt

def _extend_reviewed(bindings,cards,native_party,boxed_rows):
    """Only native-observed exact row(s) become a view, never guess others."""
    require(type(native_party)==tuple and type(boxed_rows)==tuple,'exact native observations required')
    require(cards[QUILAVA] in native_party and cards[ROWLET][:80] in boxed_rows,
            'native H&S party/box evidence incomplete')
    out=[]
    for b in bindings:
        require(b.identity in cards and not any(v.world==HNS for r in b.revisions for v in r.views),
                'unexpected existing H&S binding')
        r=b.revision(0);card=cards[b.identity]
        # Quilava has only been verified as a party member. Its canonical
        # owner remains playable, but an unsupported H&S boxed view refuses.
        box=card[:80] if b.identity==ROWLET else None
        out.append(replace(b,revisions=(replace(r,views=(*r.views,View(HNS,(card,),box))),*b.revisions[1:])))
    return tuple(out)

R79_PC_BASELINE='c49e42bf8d10654ca437bca4f3c27491dfb09be5a6bc08b0b38c661d3b75b4d3'
LOCAL_CYNDAQUIL='3aa9c76262c01e66'

def stage_pc_diagnostic(rom,raw,cards):
    """Private authored test projection onto prior actual H&S PC field.
    Do not publish as canonical ownership or merge its unrelated local mon.
    """
    from xgba_shared_pc_hns_fr import profiles
    from xgba_shared_pc_ledger import read,checksum
    from xgba_tardis_party import checked_sections,EXPECTED_TABLE,HNS_PARTY,HNS_PARTY_COUNT
    _checked_rom(rom)
    require(digest(raw)==R79_PC_BASELINE,'exact reviewed native PC diagnostic seed required')
    s=read(profiles()[HNS],rom,raw)
    require(tuple(uid(x) for x in s.party)==(ROWLET,LOCAL_CYNDAQUIL) and not s.boxed,
            'unexpected native diagnostic local ownership')
    require(set(cards)=={ROWLET,QUILAVA}
            and digest(cards[ROWLET])=='85844be81a5e2d6876177b9fe0ff77680d7eec1af6e99f74427285e100526fe5'
            and digest(cards[QUILAVA])=='079439c3492c4359c1ec3691c48efafd3ffbaa4bbf4d928aa6781e44476e5094',
            'unexpected diagnostic projection roster')
    require(uid(cards[ROWLET])==ROWLET and uid(cards[QUILAVA])==QUILAVA,
            'unexpected diagnostic identity')
    _,sec=checked_sections(raw,EXPECTED_TABLE);b=sec[1]
    out=bytearray(raw)
    # Exact native rowlet identity is relocated to box slot 1, and the
    # independent local Cyndaquil is preserved byte-for-byte in party 1.
    out[b+HNS_PARTY:b+HNS_PARTY+100]=cards[QUILAVA]
    at=sec[5]+4+80
    out[at:at+80]=cards[ROWLET][:80]
    for sid in (1,5):put16(out,sec[sid]+0xff6,checksum(out[sec[sid]:sec[sid]+EXPECTED_TABLE[sid][1]]))
    candidate=read(profiles()[HNS],rom,bytes(out))
    require(candidate.party==(cards[QUILAVA],s.party[1]) and candidate.boxed==((1,cards[ROWLET][:80]),),
            'diagnostic projection readback differs')
    return bytes(out)


R128_STAGED='b7af90d842319c0b9823ed84c30d804ddb98cc469fe77ac6b9f3f58e2dcf71d6'
R128_SAVED='26a96d77084c92073db1d5e2f6a35a21bcee8f73bf9a18c68553255084b2f23f'

def verify_native_pc_cycle(rom,bindings,cards,staged,saved,stable,cold,saved_ram,cold_ram):
    """Authenticate actual native UI withdrawal, ordinary Save and cold open.
    Return extended *candidate registry* for future portal integration only.
    No durable owner promotion or unrelated H&S native local card admitted.
    """
    from xgba_shared_pc_hns_fr import profiles,hns_aliases
    from xgba_shared_pc_ledger import read,RAM,BASE
    from xgba_shared_pc_live import _slices,plan
    _checked_rom(rom)
    require(digest(staged)==R128_STAGED and digest(saved)==R128_SAVED and saved==stable==cold,
            'exact native private ordinary Save/cold receipt differs')
    a,b=(read(profiles()[HNS],rom,x) for x in (staged,saved))
    require((a.generation,b.generation)==(7,8) and a.party[0]==cards[QUILAVA]
            and uid(a.party[1])==LOCAL_CYNDAQUIL and a.boxed==((1,cards[ROWLET][:80]),)
            and b.party==(*a.party,cards[ROWLET]) and not b.boxed,
            'native PC withdrawal lost, duplicated or altered a Pokémon')
    require(b.storage==a.storage[:84]+bytes(80)+a.storage[164:],
            'unrelated native PC metadata changed')
    require(not plan(b,b,hns_aliases(0x020124d0,0x02009ef0),saved_ram).changes,
            'ordinary native Save aliases differ')
    require(len(cold_ram)==RAM,'complete cold EWRAM required')
    for address,raw in _slices(b,hns_aliases(0x020124b8,0x02009ed8)):
        now=cold_ram[address-BASE:address-BASE+len(raw)]
        delta=tuple((i,x,y) for i,(x,y) in enumerate(zip(raw,now)) if x!=y)
        expected=((330,10,0),(430,10,0),(530,10,0)) if address==0x02034764 else ()
        require(delta==expected,'unreviewed cold native alias normalization')
    return _extend_reviewed(bindings,cards,b.party,tuple(x for _,x in a.boxed))
