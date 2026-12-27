"""Exact private RR battle adapter for one origin-tagged held XP item.

No host or transfer activation. Materializes the reviewed R93 alias and
two narrow expanded-engine hooks, retaining native Lucky Egg's 25/10 factor and ordinary 10/10 calculation. A private artificial pre-battle fixture changes only the held
slot and first move for an identical three-way battle acceptance.
"""
from pathlib import Path
from hashlib import sha256
import json,struct
from xgba_held_xp_effect import (BASE,RR_ID,GG_ID,EFFECTS,DIAG_ALIAS,ITEM_SLOT,GET_EFFECT,
    XP_BRANCH,XP_EXIT,DIVIDE,Thumb,foreign_alias,validate_rom,select_effect,source_receipt,require,digest)
from xgba_item_compatibility import PROFILES,name_key
from xgba_tardis_rr_party_witness import read_flash,RR_LAYOUT
from xgba_tardis_shared_potion import checked_sections,checksum

GET_CALL=0x1094716
GET_CONT=0x1094720
POST_XP=0x1094994
POST_CONT=0x109499e
EXP_ENTRY=0x10946ee
EXP_END=0x1094b68
TAIL=0x1fd4000
SENTINEL=254
CONTEXT_SHA='b406add5dbd6eb206eb35cd5d07e34f88e4c2b002589f0e834465e6a19e9e1f6'
RR_SEED='32c5ced6c151a2262f93d6b0e00a093edb1d0c12ed0ad919a0b89cc568d8c5d0'
PARTY=0x02024284
MOVE=85  # exact destination native Thunderbolt, test fixture only
MOVE_TABLE=0x11521d0
MOVE_NAMES=0x10eeedc

def halfwords(*v):return struct.pack('<'+'H'*len(v),*v)
def held_hook():
    t=Thumb(BASE+TAIL)
    t.label('get')
    # Expanded RR GetExp has just sanitized held item ID into r1 and
    # resolved its actual native item row at r0. Replay its ldrb.
    t.emit(0x7c83) # ldrb r3,[r0,#18]
    t.emit(0x2b28);t.branch(1,'get_restore')
    t.emit(0xb404);t.literal(2,DIAG_ALIAS);t.emit(0x4291);t.emit(0xbc04)
    t.branch(1,'get_restore');t.emit(0x2300|SENTINEL)
    t.label('get_restore')
    # Original r7 literal, stack-held-effect receipt and subsequent r3
    # save. The diagnostic sentinel exists in this caller's stack only.
    t.literal(7,0x02023d74);t.emit(0x9307);t.emit(0x6823);t.emit(0x9301)
    t.emit(0xb404);t.literal(2,BASE+GET_CONT+1);t.emit(0x4694);t.emit(0xbc04);t.emit(0x4760)
    t.label('factor')
    # Native 25/10 default is initialized by the actual original code at
    # 0x09194990. Preserve that factor for local Lucky Egg; normal item
    # still takes the native 10/10 branch.
    t.emit(0x9a07);t.emit(0x2a00|SENTINEL);t.branch(0,'foreign')
    t.emit(0x2a28);t.branch(0,'factor_return');t.emit(0x220a);t.emit(0x9204)
    t.emit(0xe003) # B over four 16-bit foreign-path instructions
    t.label('foreign')
    t.emit(0x2214);t.emit(0x9204) # 20/10 source-specific Kinder Egg factor
    t.emit(0x2228);t.emit(0x9207) # Restore native held-effect class for subsequent engine checks.
    t.label('factor_return');t.literal(2,BASE+POST_CONT+1);t.emit(0x4710)
    return t.finish(),dict(t.labels)

def materialize(rr,ghost):
    """Exact candidate with a narrowly scoped real-game XP dispatch hook."""
    validate_rom(rr,RR_ID);validate_rom(ghost,GG_ID)
    require(digest(rr[EXP_ENTRY:EXP_END])==CONTEXT_SHA,'expanded native GetExp context differs')
    # The temporary held-effect stack discriminator cannot escape into an
    # intervening ordinary stack-load path before factor resolution.
    mid=rr[GET_CONT:POST_XP]
    require(not any(v&0xf8ff==0x9807 for v, in struct.iter_unpack('<H',mid)),'unexpected intermediate held-effect stack read')
    require(rr[TAIL:TAIL+4096]==b'\xff'*4096,'native hook tail occupied')
    base=PROFILES[RR_ID][1]
    require(all(rr[base+i*44+18]!=SENTINEL for i in range(PROFILES[RR_ID][2]+1)),'foreign scratch effect collides with destination native held code')
    require(struct.unpack_from('<I',rr,((GET_CALL+2+4)&~3)+0x6e*4)[0]==0x02023d74,'native held-effect literal differs')
    alias,plan=foreign_alias(rr,ghost)
    code,labels=held_hook();require(len(code)<4096,'native hook capacity exceeded')
    out=bytearray(alias)
    # Address 0x09194716 is halfword aligned, not word aligned.
    # Absolute Thumb veneer uses the aligned literal at +6.
    out[GET_CALL:GET_CONT]=halfwords(0x4b01,0x4718,0x46c0)+struct.pack('<I',labels['get']|1)
    # The factor hook uses r2 (the original first instruction overwrites it).
    out[POST_XP:POST_CONT]=halfwords(0x4a00,0x4710)+struct.pack('<I',labels['factor']|1)+halfwords(0x46c0)
    out[TAIL:TAIL+len(code)]=code
    result=bytes(out)
    require(result[XP_BRANCH:XP_EXIT]==rr[XP_BRANCH:XP_EXIT],'native Lucky Egg arithmetic changed')
    spans=sorted(((GET_CALL,GET_CONT),(POST_XP,POST_CONT),(TAIL,TAIL+len(code))))
    cursor=0
    for lo,hi in spans:
        require(result[cursor:lo]==alias[cursor:lo],'hook escaped reviewed span');cursor=hi
    require(result[cursor:]==alias[cursor:],'hook escaped reviewed span')
    return result,{'source_identity':plan['identity'],'destination_alias':DIAG_ALIAS,'native_lucky_slot':ITEM_SLOT,
        'candidate_sha256':digest(result),'expanded_xp_context_sha256':CONTEXT_SHA,'native_lucky_factor_tenths':25,'foreign_kinder_factor_tenths':20,
        'native_runtime_transfer_enabled':False}

def fixture(rr,seed,held):
    """Test-only setup: exact donor starter; equip one held ID, teach first
    move Thunderbolt for a short controlled encounter, recalculate the one
    affected native save section CRC. No actual acquisition or transfer.
    """
    validate_rom(rr,RR_ID)
    require(digest(seed)==RR_SEED,'exact fictional RR starter seed required')
    require(held in (0,ITEM_SLOT,DIAG_ALIAS),'unreviewed fixture held item')
    gen,mon=read_flash(seed)
    require(gen==1 and mon.species_id==155 and mon.experience==134 and mon.native_held_item_id==139,'starter fixture drift')
    # Literal RR move name and record PP must be as reviewed, no cross-origin mapping.
    raw_name=rr[MOVE_NAMES+MOVE*17:MOVE_NAMES+(MOVE+1)*17]
    require(name_key(raw_name.split(b'\xff')[0]+b'\xff')=='THUNDERBOLT' and rr[MOVE_TABLE+MOVE*12+4]==15,'native Thunderbolt metadata drift')
    _,secs=checked_sections(seed,RR_LAYOUT);start=secs[1]+0x38;out=bytearray(seed)
    struct.pack_into('<H',out,start+0x22,held)
    struct.pack_into('<H',out,start+0x2c,MOVE)
    out[start+0x34]=15
    at=secs[1];struct.pack_into('<H',out,at+0xff6,checksum(out[at:at+RR_LAYOUT[1][1]]))
    require(checked_sections(out,RR_LAYOUT)==(gen,secs),'fixture section checksum failed')
    allowed={start+0x22,start+0x23,start+0x2c,start+0x2d,start+0x34,at+0xff6,at+0xff7}
    require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(seed,out))),'fixture changed unrelated save bytes')
    return bytes(out)
