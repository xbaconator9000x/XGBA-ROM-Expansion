"""Same-player first-visit native joint host; one reviewed native Ghost starter.

The sealed initial player is sourced from the exact ordinary Johto save. Both
GG and RR new-game saves must demonstrate that player before startup. Unlike
the independent-trainer R80 fixture, this bridge rejects missing/downgraded V2
identity. It permits the reviewed initially empty RR destination but never an
empty authoritative active party.
"""
import json,sys,struct
from dataclasses import replace
from pathlib import Path
from xgba_trainer_identity import Trainer,HNS,GG,RR,verify_same,same_owner,_read as trainer_snapshot,verify_binding_ots
from xgba_shared_pc_ledger import read,require,digest,Binding,Revision,View,uid
from xgba_shared_pc_rr_ghost import profiles,extend_walk_revisions
from xgba_shared_pc_bag import seed,stage_joint,encode,decode
from xgba_tardis_party import unpack_record,u16,u32
from xgba_tardis_shared_potion import durable_write

JOHTO_ORIGIN='bbc97c0d4859b07825ade07816a38b3eb3e7ddfa5e68cff0b65d6f3abedfa185'
GHOST_ORIGIN='fdd618ec5c238f10cc3be1773918f4262e7597e11cef0ca8faf0eb79a17c894f'
RR_EMPTY='48666a83a12759d72e2b4b19035682169ce09935fd6f2d1c24a99d1913ad4ead'

def rowlet_projection(card,trainer,ghost_donor,rr_donor):
    require(len(card)==100 and same_owner(trainer,card),'native Ghost starter does not belong to campaign player')
    pid,ot,parts=unpack_record(card)
    g,a,e,m=(parts[k] for k in 'GAEM')
    require(card[18:20]==b'\x02\x02' and u16(g,0)==1 and u16(g,2)==0 and a[:8]==struct.pack('<4H',33,45,0,0),'unreviewed native Ghost starter species/moves/item')
    gg_growth=struct.unpack_from('<3I',ghost_donor,0x253ae4+3*404+5*4);rr_growth=struct.unpack_from('<3I',rr_donor,0x1155d4c+5*4)
    require(gg_growth==(135,179,236) and rr_growth==(134,179,236),'native level curve drift')
    level=card[84];xp=u32(g,4);require(level in (5,6) and gg_growth[level-5]<=xp<gg_growth[level-4],'native starter XP/level drift')
    require(g[8]==0 and sum(e[:6])==0 and e[6:]==bytes(6) and m[8:]==bytes(4)
            and card[80:84]==bytes(4) and card[85]==255 and a[10:12] in (b'\0\0',b'\x23\x23')
            and 0<=a[8]<=35 and 0<=a[9]<=40,'unreviewed native Ghost starter condition')
    require(u32(m,4)>>30==(2 if pid&1 else 0),'native ability selector and PID parity incompatible')
    require(u16(m,2)&127==5 and u16(m,2)>>15==trainer.gender,'native Ghost starter origin differs')
    require(255 in card[8:18],'unsupported native starter nickname')
    out=bytearray(100);out[:28]=card[:28]
    end=out[8:18].index(255)+8;out[end:18]=b'\xff'*(18-end)
    struct.pack_into('<HHI',out,32,252,0,rr_growth[level-5]+xp-gg_growth[level-5])
    out[40:42]=g[8:10];out[42]=3
    struct.pack_into('<4H',out,44,821,829,0,0);out[52:54]=a[8:10]
    out[56:68]=e;out[68:70]=m[:2];struct.pack_into('<H',out,70,u16(m,2)&0x87ff)
    struct.pack_into('<I',out,72,u32(m,4)&0x3fffffff);out[76:80]=m[8:12]
    out[80:]=card[80:]
    require(same_owner(trainer,bytes(out)) and out[:8]==card[:8],'starter projected identity drift')
    return bytes(out)

def registry(receipts,gd,rd):
    base=Path(receipts);johto=(base/'johto.sav').read_bytes();origin=(base/'ghost-origin.sav').read_bytes()
    require(digest(johto)==JOHTO_ORIGIN and digest(origin)==GHOST_ORIGIN,'unreviewed same-player origin receipts')
    trainer=trainer_snapshot(HNS,johto).player
    roms={GG:Path(gd).read_bytes(),RR:Path(rd).read_bytes()}
    ps=profiles();ps[RR]=replace(ps[RR],allow_empty_seed=True)
    g=read(ps[GG],roms[GG],origin);verify_same(trainer,trainer_snapshot(GG,origin))
    require(len(g.party)==1 and not g.boxed,'unreviewed new native Ghost roster')
    card=g.party[0];rr=rowlet_projection(card,trainer,roms[GG],roms[RR])
    # RR's two previously observed native PP padding/normalisation variants
    rr2=bytearray(rr);rr2[54:56]=b'\x23\x23';rr2[79]=128
    # Leave both box bindings explicitly unsupported for this new identity;
    # actual new native box encoding must be reviewed before enabling it.
    b=Binding(uid(card),GG,'ghost-grey.1.0.5.species.0001',(Revision(0,card,(View(GG,(card,),None),View(RR,(rr,bytes(rr2)),None))),))
    bs=(extend_walk_revisions(b),);verify_binding_ots(bs)
    return ps,bs,roms,trainer

def initialize(receipts,gd,rd,g,r):
    require(digest(g)==GHOST_ORIGIN and digest(r)==RR_EMPTY,'wrong exact same-player ordinary seed')
    ps,bs,roms,t=registry(receipts,gd,rd)
    gs,rs=read(ps[GG],roms[GG],g),read(ps[RR],roms[RR],r)
    require(not rs.party and not rs.boxed and len(gs.party)==1,'first visit not empty')
    return seed(GG,(gs,rs),bs,roms,1,trainer=t),bs,t

def main(args):
    if len(args)==7 and args[0]=='--joint-initialize':
        _,receipts,gd,rd,g,r,out=args
        j,bs,t=initialize(receipts,gd,rd,Path(g).read_bytes(),Path(r).read_bytes())
        durable_write(Path(out),(json.dumps(encode(j,bs),separators=(',',':'))+'\n').encode())
        print('SEALED TRAINER JOINT bootstrap generation 1, own Ghost starter, empty Radical Red native destination',flush=True)
        return
    if len(args)==18 and args[0]=='--joint-stage':
        _,s,t,generation,receipts,gd,rd,old,sf,tf,ss,ts,sp,tp,so,to,splan,tplan=args
        ps,bs,roms,trainer=registry(receipts,gd,rd)
        state=decode(json.loads(Path(old).read_text()),bs,expected_trainer=trainer)
        plan=stage_joint(state,read(ps[s],roms[s],Path(sf).read_bytes()),read(ps[t],roms[t],Path(tf).read_bytes()),bs,roms,Path(ss).read_bytes(),Path(ts).read_bytes(),int(sp,16),int(tp,16),generation=int(generation),portal=True)
        a,b=plan.native_packets()
        for p,data in ((so,plan.transfer.pair.source_after),(to,plan.transfer.pair.destination_after),(splan,a),(tplan,b)):
            durable_write(Path(p),data)
        durable_write(Path(old).with_name('candidate.json'),(json.dumps(encode(plan.candidate,bs),separators=(',',':'))+'\n').encode())
        print('SEALED TRAINER JOINT verified generation='+str(plan.candidate.pc.generation)+' party='+repr(tuple((x.identity,x.position.kind,x.position.index) for x in plan.candidate.pc.owned)),flush=True)
        return
    raise ValueError('invalid same-player joint host arguments')
if __name__=='__main__':main(sys.argv[1:])
