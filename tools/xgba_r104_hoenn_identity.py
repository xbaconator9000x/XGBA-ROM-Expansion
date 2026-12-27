"""Reviewed Ghost→Hoenn same-player initial projection, no story flag rewrite.

One canonical origin card and reviewed shared capture-ball identities.
No resident write/publication: native host must commit and guard these bytes.
"""
import struct
from xgba_trainer_identity import GG,capture,from_native,same_owner
from xgba_tardis_opening_three import hns_ghost
from xgba_tardis_party import FR_LAYOUT,unpack_record,pack_record,u16,put16,u32,put32
from xgba_tardis_shared_potion import digest,identity,checked_sections
from xgba_tardis_hoenn_party import EE_LAYOUT,EE_PARTY,EE_PARTY_COUNT,check_crc,check_changes
from xgba_tardis_shared_transition import native,ee_initial_arrival,FIELDS,put_pocket
from xgba_tardis_machine_bag import load_profiles
from xgba_tardis_ghost_bag import PROFILE as GHOST, capture as ghost_bag, rewrite as ghost_rewrite
from regional_bag import RegionalLedger,project
EE_FIRST='c93b15a5c0935fc32edc86c3cd6bb002755dbb4892964849ba78edea9803cb88'
R54_GHOST='a018123339c6b914097289b30a4598a0bc833e0bc922ed9ba5926922daed2104'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def fixture_three_balls(rom,source):
    """A separately explicit bag-only test fixture, never natural acquisition."""
    require(digest(source)==R54_GHOST,'exact actual source save required')
    g,_=checked_sections(source,FR_LAYOUT);capture(GG,rom,source)
    require(ghost_bag(rom,source)==((),()),'fixture source already owns items')
    ledger=RegionalLedger((('item:POKE_BALL','single-use',3),),(),GHOST.name,0)
    return ghost_rewrite(rom,source,ledger,expected_sha=digest(source),expected_save_generation=g)
def ee_card(card,who):
    """Carry authentic Ghost Rowlet identity, original fields in canonical source."""
    modern=hns_ghost(card,who)
    pid,ot,b=unpack_record(modern)
    g,a,m=(bytearray(b[k]) for k in 'GAM')
    require((u16(g,0)&2047,u16(a,0),u32(m,8))==(1524,935,1<<29),'unreviewed Rowlet representation')
    put16(g,0,(u16(g,0)&~2047)|1573);put16(a,0,848);m[1]=209
    return pack_record(modern[:32],{**b,'G':g,'A':a,'M':m},modern[80:])
def stage(ghost_rom,source,dest):
    require(digest(dest)==EE_FIRST,'exact first native Littleroot save required')
    ee_initial_arrival(dest)
    s=capture(GG,ghost_rom,source)
    require(len(s.party)==1 and not s.boxes and same_owner(s.player,s.party[0]),'one reviewed same-player Ghost Rowlet required')
    _,orig=checked_sections(source,FR_LAYOUT)
    card=ee_card(s.party[0],identity(source,orig[0]))
    require(same_owner(s.player,card),'native projection changed original owner')
    shared,local=ghost_bag(ghost_rom,source)
    eg,es,ee_slots=native(dest,'ee')
    require(not ee_slots,'first native Hoenn shared pocket not empty')
    profile=load_profiles()['hoenn']
    ledger=RegionalLedger(shared,((GHOST.name,local),),profile.name,1)
    want,local_ee=project(ledger,profile)
    require(not want.escrow and not local_ee and all(profile.native[i].semantic in ('item:MASTER_BALL','item:GREAT_BALL','item:POKE_BALL') for i,_ in want.native),'unreviewed shared Hoenn item')
    out=bytearray(dest);z,b=es[0],es[1]
    out[z:z+9]=s.player.native();out[z+10:z+14]=s.player.ot_id.to_bytes(4,'little')
    put32(out,b+EE_PARTY_COUNT,1);out[b+EE_PARTY:b+EE_PARTY+100]=card
    allowed={*range(z,z+9),*range(z+10,z+14),*range(b+EE_PARTY_COUNT,b+EE_PARTY_COUNT+4),*range(b+EE_PARTY,b+EE_PARTY+100)}
    allowed.update(put_pocket(out,es,FIELDS['ee']['balls'],want.native,'ee'))
    check_crc(out,es,EE_LAYOUT,(0,1));check_changes(dest,out,allowed,es,(0,1))
    require(checked_sections(out,EE_LAYOUT)==(eg,es) and from_native(bytes(out[z:z+14]))==s.player,'native trainer/projected generation drift')
    require(native(out,'ee')[2]==tuple(('balls',i,q) for i,q in want.native),'native common bag projection drift')
    return bytes(out),dict(trainer=s.player.doc(),origin_sha=digest(source),canonical_card_sha=digest(s.party[0]),native_card_sha=digest(card),bag=shared,local=local,native_projection_sha=digest(out))

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('fixture','project'))
    for name in ('ghost_rom','source','output'):p.add_argument(name,type=Path)
    p.add_argument('--ee-first',type=Path)
    a=p.parse_args();r=a.ghost_rom.read_bytes();s=a.source.read_bytes()
    if a.mode=='fixture':out=fixture_three_balls(r,s);receipt=dict(sha=digest(out))
    else:
        if a.ee_first is None:p.error('project requires --ee-first')
        out,receipt=stage(r,s,a.ee_first.read_bytes())
    with a.output.open('xb') as f:f.write(out)
    print(json.dumps(receipt,sort_keys=True))
