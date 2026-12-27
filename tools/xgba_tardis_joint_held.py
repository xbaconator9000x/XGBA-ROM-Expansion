"""Exact, opt-in same-player resident Kinder Egg custody test.

The only supported portable held effect is the authenticated Ghost-origin
Kinder Egg (197 at origin, RR private alias 375). A fixture equips it onto
the naturally acquired R92 Ghost Rowlet; no other gameplay fields are edited.
The held origin receipt is sealed alongside the V2 party/bag ledger. Arbitrary
held-item acquisition, removal, sale, or other effects remain unsupported.
"""
import json,sys,struct
from dataclasses import replace
from pathlib import Path
from xgba_trainer_identity import HNS,GG,RR,verify_same,same_owner,_read as trainer_snapshot,verify_binding_ots
from xgba_shared_pc_ledger import read,require,digest,Binding,Revision,View,uid
from xgba_shared_pc_rr_ghost import profiles,extend_walk_revisions
from xgba_shared_pc_bag import seed,stage_joint,encode,decode
from xgba_tardis_joint_trainer import JOHTO_ORIGIN,GHOST_ORIGIN,RR_EMPTY,rowlet_projection
from xgba_tardis_party import unpack_record,pack_record,put16,u16
from xgba_tardis_shared_potion import checked_sections,checksum,FR_LAYOUT,durable_write
from xgba_held_xp_effect import GG_ID,RR_ID,ITEM_SLOT,DIAG_ALIAS,source_receipt,select_effect,validate_rom
from xgba_rr_held_xp_live import materialize
from xgba_tardis_pair_bag_live import RR_ROWLET_ONLY_ROM,RR_HELD_RESIDENT_ROM

SCHEMA='xgba-joint-held-origin-v1'
HELD_GHOST_SEED='74391b546c96dd71f5f6598cc0a6363c670bbcd6b9407501a52d4d7b44cf18f6'
R94_EFFECT_ROM='f57d85af98c180fd61e261ce70c13bc1db334a6261ff71eee1d25eb0c3a35890'

def equip_ghost(card,item):
    _,_,blocks=unpack_record(card);g=bytearray(blocks['G']);put16(g,2,item)
    return pack_record(card[:32],{**blocks,'G':bytes(g)},card[80:])

def held_fixture(ghost,raw):
    validate_rom(ghost,GG_ID)
    require(digest(raw)==GHOST_ORIGIN,'only exact naturally acquired R92 Ghost starter fixture allowed')
    _,sec=checked_sections(raw,FR_LAYOUT);at=sec[1]+0x38;card=raw[at:at+100]
    require(u16(unpack_record(card)[2]['G'],2)==0,'source already holds an item')
    out=bytearray(raw);out[at:at+100]=equip_ghost(card,ITEM_SLOT)
    b=sec[1];put16(out,b+0xff6,checksum(out[b:b+FR_LAYOUT[1][1]]))
    require(digest(out)==HELD_GHOST_SEED,'held-only fixture drift')
    return bytes(out)

def combine_rom(rr,ghost,resident):
    require(digest(resident)==RR_ROWLET_ONLY_ROM,'unreviewed resident RR cartridge')
    patched,receipt=materialize(rr,ghost)
    require(digest(patched)==R94_EFFECT_ROM,'unreviewed held-effect patch')
    result=bytearray(resident);count=0
    for i,(a,b) in enumerate(zip(rr,patched)):
        if a!=b:
            require(resident[i]==a,'resident and held-effect native allocations overlap')
            result[i]=b;count+=1
    require(count==569 and digest(result)==RR_HELD_RESIDENT_ROM,'combined resident held-effect cartridge drift')
    return bytes(result)

def held_binding(card,trainer,ghost_donor,rr_donor):
    require(u16(unpack_record(card)[2]['G'],2)==ITEM_SLOT,'unreviewed source held item')
    plain=equip_ghost(card,0)
    rr=bytearray(rowlet_projection(plain,trainer,ghost_donor,rr_donor));put16(rr,34,DIAG_ALIAS)
    rr2=bytearray(rr);rr2[54:56]=b'\x23\x23';rr2[79]=128
    b=Binding(uid(card),GG,'ghost-grey.1.0.5.species.0001',(Revision(0,card,(View(GG,(card,),None),View(RR,(bytes(rr),bytes(rr2)),None))),))
    return extend_walk_revisions(b)

def origin_binding(binding):
    receipt=source_receipt(GG_ID);origin=select_effect(receipt,GG_ID);foreign=select_effect(receipt,RR_ID)
    require(origin['native_slot']==ITEM_SLOT and origin['percent']==200 and foreign['diagnostic_alias_slot']==DIAG_ALIAS and foreign['percent']==200,'held origin effect receipt drift')
    for rev in binding.revisions:
        require(u16(unpack_record(rev.canonical)[2]['G'],2)==ITEM_SLOT,'canonical held identity drift')
        require(all(u16(unpack_record(c)[2]['G'],2)==ITEM_SLOT for c in rev.view(GG).parties),'Ghost held identity drift')
        require(all(u16(c,34)==DIAG_ALIAS for c in rev.view(RR).parties),'RR held alias drift')
        require(rev.view(GG).boxed is None and rev.view(RR).boxed is None,'unreviewed held boxed codec')
    return {'mon_uid':binding.identity,'origin_receipt':receipt,'native_slots':{GG:ITEM_SLOT,RR:DIAG_ALIAS},'acquired_effect_percent':200,
            'rr_effect_candidate_sha256':RR_HELD_RESIDENT_ROM}

def registry(receipts,gd,rd):
    p=Path(receipts);johto=(p/'johto.sav').read_bytes();origin=(p/'ghost-origin.sav').read_bytes();held=(p/'ghost-held-origin.sav').read_bytes()
    require(digest(johto)==JOHTO_ORIGIN,'unreviewed same-player Johto origin')
    trainer=trainer_snapshot(HNS,johto).player
    roms={GG:Path(gd).read_bytes(),RR:Path(rd).read_bytes()};validate_rom(roms[RR],RR_ID)
    require(held_fixture(roms[GG],origin)==held,'unreviewed held-only Ghost seed')
    ps=profiles();ps[RR]=replace(ps[RR],allow_empty_seed=True)
    gs=read(ps[GG],roms[GG],held);verify_same(trainer,trainer_snapshot(GG,held))
    require(len(gs.party)==1 and not gs.boxed,'unreviewed held roster')
    bs=(held_binding(gs.party[0],trainer,roms[GG],roms[RR]),);verify_binding_ots(bs)
    return ps,bs,roms,trainer,origin_binding(bs[0])

def pack(state,bindings,origin):
    require(len(bindings)==1 and origin==origin_binding(bindings[0]) and state.trainer is not None,'untrusted held-origin binding or trainer')
    return {'schema':SCHEMA,'joint':encode(state,bindings),'held_origin':origin}

def unpack(doc,bindings,trainer,origin):
    require(len(bindings)==1 and origin==origin_binding(bindings[0]),'untrusted held-origin binding')
    require(isinstance(doc,dict) and set(doc)=={'schema','joint','held_origin'} and doc['schema']==SCHEMA and doc['held_origin']==origin,'missing or changed acquired held-origin receipt')
    return decode(doc['joint'],bindings,expected_trainer=trainer)

def initialize(receipts,gd,rd,g,r):
    require(digest(g)==HELD_GHOST_SEED and digest(r)==RR_EMPTY,'wrong exact same-player held fixture seeds')
    ps,bs,roms,t,origin=registry(receipts,gd,rd)
    gs,rs=read(ps[GG],roms[GG],g),read(ps[RR],roms[RR],r)
    require(not rs.party and not rs.boxed and len(gs.party)==1,'first visit not empty')
    return seed(GG,(gs,rs),bs,roms,1,trainer=t),bs,t,origin

def main(args):
    if len(args)==7 and args[0]=='--joint-initialize':
        _,receipts,gd,rd,g,r,out=args
        j,bs,t,origin=initialize(receipts,gd,rd,Path(g).read_bytes(),Path(r).read_bytes())
        durable_write(Path(out),(json.dumps(pack(j,bs,origin),separators=(',',':'))+'\n').encode())
        print('SEALED HELD JOINT bootstrap: exact Ghost-origin Kinder Egg receipt; native slot197 -> RR alias375, same-player trainer',flush=True)
        return
    if len(args)==18 and args[0]=='--joint-stage':
        from xgba_r98_resident_acquisition import handles,stage_return
        if handles(args):return stage_return(args)
        _,s,t,generation,receipts,gd,rd,old,sf,tf,ss,ts,sp,tp,so,to,splan,tplan=args
        ps,bs,roms,trainer,origin=registry(receipts,gd,rd)
        state=unpack(json.loads(Path(old).read_text()),bs,trainer,origin)
        plan=stage_joint(state,read(ps[s],roms[s],Path(sf).read_bytes()),read(ps[t],roms[t],Path(tf).read_bytes()),bs,roms,Path(ss).read_bytes(),Path(ts).read_bytes(),int(sp,16),int(tp,16),generation=int(generation),portal=True,allow_rr_held=True)
        a,b=plan.native_packets()
        for p,data in ((so,plan.transfer.pair.source_after),(to,plan.transfer.pair.destination_after),(splan,a),(tplan,b)):
            durable_write(Path(p),data)
        durable_write(Path(old).with_name('candidate.json'),(json.dumps(pack(plan.candidate,bs,origin),separators=(',',':'))+'\n').encode())
        print('SEALED HELD JOINT verified generation='+str(plan.candidate.pc.generation)+' origin='+str(origin['origin_receipt']['identity'])+' native='+str(origin['native_slots'][t]),flush=True)
        return
    raise ValueError('invalid held joint host arguments')
if __name__=='__main__':main(sys.argv[1:])
