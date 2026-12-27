"""R98 exact witnessed starter/XP/EV custody promotion at the native portal.

Narrow first acquisition in the running R95 same-player held campaign. Only
one exact prior ledger, one naturally won native battle receipt, and one
actual normal Pallet portal save can promote this ownership. No game state
is fabricated, no native progression fields or source records are edited.
"""
import json,struct
from pathlib import Path
from dataclasses import replace
from xgba_r98_native_starter import verify_battle,fields,ROWLET_UID,STARTER_UID
from xgba_tardis_joint_held import registry as old_registry,unpack as old_unpack,origin_binding,RR_HELD_RESIDENT_ROM
from xgba_shared_pc_ledger import read,observe,Binding,Revision,View,validate_ledger,require,digest
from xgba_shared_pc_bag import stage_joint,encode,decode
from xgba_trainer_identity import GG,RR,capture,same_owner,verify_binding_ots
from xgba_tardis_party import unpack_record,pack_record,u16,u32,put16,put32
from xgba_tardis_shared_potion import durable_write
from xgba_ghost_foreign_cyndaquil import SLOT,ITEM,MOVE
from xgba_item_compatibility import PROFILES,RR_ID
from xgba_tardis_pair_bag_live import region

PRIOR='937c899da52fe5a2cef4ac2e287a83ea7cff9b45729dd9f6792b47e32c31a075'
PORTAL='c2a04144c9909424f3b99d99b1963cf59bdd70bfc27779060f4a2ea1d8ff1f55'
GG_OLD='299da19b28dae71fd9d013d85501d2daa5d676412d9bba62a0aabaa197edaa7f'
GG_MOUNT='3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4'
SCHEMA='xgba-joint-r98-native-acquisition-v1'

def project_rowlet(g,rr,ghost_donor,rr_donor):
    require(rr[:8]==g[:8] and fields(rr)['species']==252 and fields(rr)['held']==375,'rowlet origin/alias drift')
    curves=(struct.unpack_from('<2I',ghost_donor,0x253ae4+3*404+8*4),struct.unpack_from('<2I',rr_donor,0x1155d4c+8*4))
    require(curves==((314,419),(314,419)) and rr[84]==8 and 314<=u32(rr,36)<419,'unreviewed native level curve')
    _,_,blocks=unpack_record(g);grow=bytearray(blocks['G']);moves=bytearray(blocks['A'])
    require(u16(grow,0)==1 and u16(grow,2)==197 and u32(grow,4)==204 and rr[44:52]==struct.pack('<4H',821,829,0,0),'source Rowlet canonical mapping drift')
    put32(grow,4,u32(rr,36));grow[9]=rr[41];moves[8:10]=rr[52:54]
    result=pack_record(g[:32],{**blocks,'G':bytes(grow),'A':bytes(moves),'E':rr[56:68]},rr[80:])
    require(result[:8]==rr[:8] and unpack_record(result)[2]['E']==rr[56:68],'rowlet canonical EV/OT drift')
    return result

def project_cyndaquil(rr,ghost_donor,rr_donor):
    n=fields(rr)
    require((n['uid'],n['species'],n['held'],n['xp'],n['level'],n['moves'])==(STARTER_UID,155,139,134,5,(33,43,0,0)),'unreviewed actual acquired starter')
    require(SLOT==440 and ITEM==52 and MOVE==355 and rr[42:44]==b'\x03\x00' and u32(rr,72)>>30==0 and u32(rr,0)&1==0,'unreviewed native starter ball/ability')
    require(struct.unpack_from('<2I',ghost_donor,0x253ae4+3*404+5*4)==(135,179) and struct.unpack_from('<2I',rr_donor,0x1155d4c+5*4)==(134,179),'unreviewed native starter growth')
    head=bytearray(rr[:32]);head[28:32]=bytes(4);g=bytearray(rr[32:44]);a=bytearray(rr[44:56]);m=bytearray(rr[68:80])
    put16(g,0,SLOT);put16(g,2,ITEM);put32(g,4,135);g[10:12]=bytes(2);put16(a,0,MOVE);a[10:12]=bytes(2)
    m[1]=0xfe;put16(m,2,u16(m,2)|(4<<11))
    result=pack_record(head,dict(G=bytes(g),A=bytes(a),E=rr[56:68],M=bytes(m)),rr[80:])
    require(result[:8]==rr[:8] and u32(unpack_record(result)[2]['M'],4)==u32(rr,72),'native starter IV or OT mismatch')
    return result

def oran_receipt(rr):
    row=rr[PROFILES[RR_ID][1]+139*44:PROFILES[RR_ID][1]+140*44]
    require(tuple(row[18:20])==(1,10),'native acquired Oran Berry effect drift')
    return {'mon_uid':STARTER_UID,'origin':'radical-red.4.1.item.008b','source_native_slot':139,'native_slots':{RR:139,GG:52},
            'source_record_sha256':digest(row),'source_hold_effect':1,'source_hold_parameter':10,'target_reviewed_cart_sha256':GG_MOUNT}

def registry(receipts,gd,rd):
    p=Path(receipts);ps,bs,roms,trainer,held=old_registry(receipts,gd,rd)
    fetch=lambda n:(p/n).read_bytes()
    battle=verify_battle(p,gd,rd,fetch('rr-held-resident.gba'),fetch('r98-rr-revisit.sav'),fetch('r98-prebattle-native.sav'),fetch('r98-postbattle-native.sav'),fetch('r98-postbattle-cold.sav'))
    source=fetch('r98-return-native.sav');require(digest(source)==PORTAL,'unreviewed native postbattle portal Save')
    a,b=(capture(RR,roms[RR],d) for d in (fetch('r98-postbattle-native.sav'),source))
    require(b.generation==5 and b.player==a.player==trainer and len(b.party)==2 and not b.boxes,'unreviewed portal ownership or native generation')
    require(all(same_owner(trainer,c) for c in b.party) and region(RR).capture(roms[RR],source)==battle['bag'],'native portal own identity or bag drift')
    # Only genuine walking friendship can change between actual battle Save
    # and actual portal Save. No new catch, held item, PP, EV or stat revision.
    for x,y in zip(a.party,b.party):
        require(y[41]>=x[41] and x[:41]+x[42:]==y[:41]+y[42:],'unreviewed portal walking revision')
    rr,c=b.party;orig=bs[0];old=orig.revision(0).canonical
    rowlet=project_rowlet(old,rr,roms[GG],roms[RR]);cyndaquil=project_cyndaquil(c,roms[GG],roms[RR])
    n=len(orig.revisions);rev=Revision(n,rowlet,(View(GG,(rowlet,),None),View(RR,(rr,),None)))
    r=Binding(orig.identity,orig.origin,orig.species,orig.revisions+(rev,),orig.progression+(max(orig.progression)+1,))
    s=Binding(c[:8].hex(),RR,'radical-red.4.1.species.009b',(Revision(0,c,(View(RR,(c,),None),View(GG,(cyndaquil,),None))),))
    bindings=(r,s);verify_binding_ots(bindings)
    origins=(origin_binding(r),oran_receipt(roms[RR]))
    require(origins[0]==held,'original acquired held identity changed')
    return ps,bindings,roms,trainer,origins,source

def acquisition(prior,receipts,gd,rd,source,destination):
    require(digest(prior)==PRIOR and digest(source)==PORTAL and digest(destination)==GG_OLD,'unreviewed acquisition source/destination or prior ledger')
    ps,oldb,roms,t,held=old_registry(receipts,gd,rd)
    state=old_unpack(json.loads(prior),oldb,t,held)
    require(state.pc.active==RR and state.pc.generation==4 and len(state.pc.owned)==1 and state.pc.owned[0].identity==ROWLET_UID,'native acquisition authoritative prior mismatch')
    ps,bs,roms,trainer,origins,expected=registry(receipts,gd,rd)
    require(source==expected,'actual source does not match sealed native portal witness')
    snap=read(ps[RR],roms[RR],source);dst=read(ps[GG],roms[GG],destination)
    require(snap.generation>state.pc.checkpoint(RR).generation and digest(dst.flash)==state.pc.checkpoint(GG).flash_sha,'native acquisition stale checkpoint')
    rows=observe(snap,bs,state.pc.owned)
    require(tuple(x.identity for x in rows)==(ROWLET_UID,STARTER_UID) and rows[0].revision==len(bs[0].revisions)-1 and rows[1].revision==0,'native exact acquired identity/earned revision mismatch')
    worlds=tuple(snap.checkpoint(rows) if w.world==RR else w for w in state.pc.worlds)
    promoted=replace(state,pc=replace(state.pc,owned=rows,worlds=worlds)).validate(bs)
    return promoted,ps,bs,roms,trainer,origins

def decode_current(doc,receipts,gd,rd):
    ps,bs,roms,trainer,origins,_=registry(receipts,gd,rd)
    require(isinstance(doc,dict) and set(doc)=={'schema','joint','held_origins','source_receipt_sha256'}
            and doc['schema']==SCHEMA and doc['held_origins']==list(origins)
            and doc['source_receipt_sha256']==PORTAL,'unreviewed promoted native acquisition receipt')
    return decode(doc['joint'],bs,expected_trainer=trainer),ps,bs,roms,trainer,origins

def handles(args):
    if len(args)!=18 or args[0]!='--joint-stage' or not Path(args[7]).is_file():return False
    prior=Path(args[7]).read_bytes()
    if digest(prior)==PRIOR:return args[1:4]==[RR,GG,'4']
    try:
        doc=json.loads(prior)
        return isinstance(doc,dict) and doc.get('schema')==SCHEMA
    except ValueError:return False

def stage_return(args):
    _,s,t,generation,receipts,gd,rd,old,sf,tf,ss,ts,sp,tp,so,to,splan,tplan=args
    source,dest=Path(sf).read_bytes(),Path(tf).read_bytes();prior=Path(old).read_bytes()
    if digest(prior)==PRIOR:
        state,ps,bs,roms,trainer,origins=acquisition(prior,receipts,gd,rd,source,dest)
    else:
        # Already promoted exact ownership remains readable on subsequent
        # reviewed trips; unknown future catches or revisions still refuse.
        state,ps,bs,roms,trainer,origins=decode_current(json.loads(prior),receipts,gd,rd)
    plan=stage_joint(state,read(ps[s],roms[s],source),read(ps[t],roms[t],dest),bs,roms,Path(ss).read_bytes(),Path(ts).read_bytes(),int(sp,16),int(tp,16),generation=int(generation),portal=True,allow_rr_held=True)
    a,b=plan.native_packets()
    for p,data in ((so,plan.transfer.pair.source_after),(to,plan.transfer.pair.destination_after),(splan,a),(tplan,b)):durable_write(Path(p),data)
    doc={'schema':SCHEMA,'joint':encode(plan.candidate,bs),'held_origins':list(origins),'source_receipt_sha256':PORTAL}
    durable_write(Path(old).with_name('candidate.json'),(json.dumps(doc,separators=(',',':'))+'\n').encode())
    print('SEALED R98 ACQUISITION native earned Rowlet Lv8 XP318 DEF EV1; native Cyndaquil local starter promoted; generation='+str(plan.candidate.pc.generation),flush=True)
