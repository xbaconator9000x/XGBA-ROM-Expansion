"""Verify a genuine R95 resident revisit plus native RR starter acquisition.

Read-only exact-owner proof. The actual vanilla-style story acquires its own
starter, unlocking the normal party menu; no flags, Pokémon, battle state or
save fields are edited by this witness. The R95 held fixture still discloses
the test Kinder Egg. This module deliberately does not authorize arbitrary
captures or cross-world return of new records.
"""
import struct
from hashlib import sha256
from xgba_trainer_identity import RR,capture,same_owner
from xgba_tardis_pair_bag_live import region
from xgba_tardis_joint_held import registry,RR_HELD_RESIDENT_ROM
from xgba_shared_pc_ledger import require,digest

BEFORE='2ebcc768cd3e6d2f43a40fd704d840b353b7a0f7bc1be4321ab4d919f3d75530'
PREBATTLE='73297839fe83e8c11fd1b431726db2bdf68a9eec02ad34c788db453bf7b3953f'
ROWLET_UID='844d618962c01e66'
STARTER_UID='ac7ed6ee62c01e66'
def fields(card):
    require(len(card)==100 and card[19]&7==2,'unreviewed occupied native RR record')
    return {'uid':card[:8].hex(),'species':struct.unpack_from('<H',card,32)[0],
            'held':struct.unpack_from('<H',card,34)[0],'xp':struct.unpack_from('<I',card,36)[0],
            'moves':tuple(struct.unpack_from('<4H',card,44)), 'pp':tuple(card[52:56]),
            'evs':tuple(card[56:62]),'level':card[84],
            'stats':tuple(struct.unpack_from('<7H',card,86))}

def verify_starter(receipts,ghost_path,rr_path,combined,before,prebattle):
    require(digest(combined)==RR_HELD_RESIDENT_ROM,'unreviewed combined RR cartridge')
    require(digest(before)==BEFORE and digest(prebattle)==PREBATTLE,'unreviewed native before/prebattle acceptance')
    ps,bs,roms,t,origin=registry(receipts,ghost_path,rr_path)
    a,b=(capture(RR,roms[RR],x) for x in (before,prebattle))
    require(a.player==b.player==t and a.generation==2 and b.generation==3,'same-player native Save generation drift')
    require(len(a.party)==1 and len(b.party)==2 and not a.boxes and not b.boxes,'native starter appended roster mismatch')
    require(a.party[0]==b.party[0] and a.party[0] in bs[0].revision(0).view(RR).parties,'imported native Rowlet changed during starter acquisition')
    require(all(same_owner(t,c) for c in b.party),'new native starter original owner differs')
    r,c=map(fields,b.party)
    require((r['uid'],r['species'],r['held'],r['xp'],r['level'],r['moves'])==(ROWLET_UID,252,375,204,6,(821,829,0,0)),'native held Rowlet drift')
    require((c['uid'],c['species'],c['held'],c['xp'],c['level'],c['moves'])==(STARTER_UID,155,139,134,5,(33,43,0,0)),'native Cyndaquil starter drift')
    bag=region(RR).capture(roms[RR],prebattle)
    require(bag==region(RR).capture(roms[RR],before)==((('item:POKE_BALL','single-use',10),),()),'ordinary native bag changed during acquisition')
    return {'trainer':t.doc(),'native_generation':b.generation,'party':[r,c],'bag':bag,'native_starter_appended':True,'native_story_flags_unmodified_by_host':True,'held_origin':origin}

POSTBATTLE='0b30e864f4e7227fac129bdab489206e5a0550c716dfb931b54c2da5cb843a71'
def verify_battle(receipts,ghost_path,rr_path,combined,before,prebattle,postbattle,cold):
    first=verify_starter(receipts,ghost_path,rr_path,combined,before,prebattle)
    require(digest(postbattle)==POSTBATTLE and postbattle==cold,'exact normal native battle Save/cold mismatch')
    ps,bs,roms,t,origin=registry(receipts,ghost_path,rr_path)
    a,b=(capture(RR,roms[RR],x) for x in (prebattle,postbattle))
    require(b.generation==4 and b.player==a.player==t and len(b.party)==2 and not b.boxes,'native postbattle ownership or generation drift')
    require(all(same_owner(t,c) for c in b.party) and all(x[:8]==y[:8] for x,y in zip(a.party,b.party)),'native battle original owner changed')
    r,c=map(fields,b.party)
    require((r['uid'],r['species'],r['held'],r['xp'],r['level'],r['evs'],r['stats'])==(ROWLET_UID,252,375,318,8,(0,0,1,0,0,0),(25,25,13,12,12,13,15)),'native earned XP/EV/stats differ')
    require(r['moves']==first['party'][0]['moves'] and r['pp']==(35,40,35,35),'native retained move/heal differs')
    require(c['uid']==STARTER_UID and c['species']==155 and c['held']==139 and c['xp']==134 and c['level']==5 and c['stats']==first['party'][1]['stats'] and c['moves']==first['party'][1]['moves'] and c['evs']==(0,0,0,0,0,0),'native unparticipating starter changed')
    require(all(x==y or i in (54,55) for i,(x,y) in enumerate(zip(a.party[1],b.party[1]))),'unreviewed nonparticipant native record changed')
    bag=region(RR).capture(roms[RR],postbattle);require(bag==first['bag'],'native common bag drift')
    return {'trainer':t.doc(),'native_generation':b.generation,'party':[r,c],'bag':bag,'native_rowlet_xp_gain':r['xp']-first['party'][0]['xp'],
            'native_rowlet_grew_two_levels':True,'native_rowlet_defense_ev_gain':1,'held_origin':origin,'native_cold_flash_exact':True}
