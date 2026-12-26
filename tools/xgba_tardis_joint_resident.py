"""Private common host entry point for the exact reviewed R80 joint native pair."""
from pathlib import Path
import json,sys
from xgba_shared_pc_rr_ghost import profiles,bindings,RR,GG
from xgba_shared_pc_ledger import read,digest,require
from xgba_shared_pc_bag import seed,stage_joint,encode,decode
from xgba_tardis_shared_potion import durable_write

GG_SEED='2032e92991ad54bb38fbf16d9d0ebf68b7b228c59565a7757c59220745e036c7'
RR_SEED='8f1e89ed75e39b638dae2e9d55391e38c62ee2a76a359d4009e1c771f5501b04'

def registry(receipts,gd,rd):
    base=Path(receipts);r76=base/'XGBA-R76-native-boxed-private';r71=base/'XGBA-R71-foreign-evolution-private'
    roms={GG:Path(gd).read_bytes(),RR:Path(rd).read_bytes()}
    files=(base/'XGBA-R73-evolved-return-private/native/rr-normal-evolved.sav',r76/'settled-moved.sav',r71/'guarded/evolved-normal.sav')
    prior,settled,ghost=(p.read_bytes() for p in files)
    wid=(base/'XGBA-R74-native-pc-private/rr-withdraw/withdrawn-normal.sav').read_bytes()
    final=(r76/'ghost-withdrawn-normal.sav').read_bytes()
    return profiles(),bindings(prior,settled,ghost,roms[RR],roms[GG],wid,final),roms

def initialize(receipts,gd,rd,g,r,generation):
    ps,bs,roms=registry(receipts,gd,rd);require(digest(g)==GG_SEED and digest(r)==RR_SEED,'exact reviewed native R80 bootstrap')
    require(generation==1,'invalid initial joint generation')
    return seed(GG,(read(ps[GG],roms[GG],g),read(ps[RR],roms[RR],r)),bs,roms,generation),bs

def main(args):
    if len(args)==7 and args[0]=='--joint-initialize':
        _,receipts,gd,rd,g,r,out=args
        state,bs=initialize(receipts,gd,rd,Path(g).read_bytes(),Path(r).read_bytes(),1)
        durable_write(Path(out),(json.dumps(encode(state,bs),separators=(',',':'))+'\n').encode())
        return
    if len(args)==18 and args[0]=='--joint-stage':
        _,s,t,generation,receipts,gd,rd,old,sf,tf,ss,ts,sp,tp,so,to,splan,tplan=args
        ps,bs,roms=registry(receipts,gd,rd)
        state=decode(json.loads(Path(old).read_text()),bs)
        plan=stage_joint(state,read(ps[s],roms[s],Path(sf).read_bytes()),read(ps[t],roms[t],Path(tf).read_bytes()),bs,roms,Path(ss).read_bytes(),Path(ts).read_bytes(),int(sp,16),int(tp,16),generation=int(generation),portal=True)
        a,b=plan.native_packets()
        for p,data in ((so,plan.transfer.pair.source_after),(to,plan.transfer.pair.destination_after),(splan,a),(tplan,b)):
            durable_write(Path(p),data)
        # Candidate ledger is a distinct sibling in the private transaction dir.
        durable_write(Path(old).with_name('candidate.json'),(json.dumps(encode(plan.candidate,bs),separators=(',',':'))+'\n').encode())
        print('SHARED JOINT verified generation='+str(plan.candidate.pc.generation)+' PC='+repr(tuple((x.identity,x.position.kind,x.position.index) for x in plan.candidate.pc.owned))+' shared='+repr(plan.candidate.bag.shared),flush=True)
        return
    raise ValueError('invalid joint host arguments')
if __name__=='__main__':main(sys.argv[1:])
