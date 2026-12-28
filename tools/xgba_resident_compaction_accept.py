"""R125 private native witness, exact R124 test owner as the only seed.

The local Ghost Ball x2 is staged explicitly on a separate synthetic test
owner. The Toss, ordinary Saves, TARDIS hops and cold Continue use native
buttons only. This is a split two-session transfer witness, not a claim
that the unresolved consecutive-hop route gate works. The command
sequence below records the actual exploratory witness; the original
native observation is documented separately. No game data bundled.
"""
import argparse, ctypes, json, struct, zipfile
from pathlib import Path
from dataclasses import replace
from xgba_shared_pc_rr_ghost import RR, GG, bindings
from xgba_shared_pc_ledger import read, digest, require, checksum, put16
from xgba_resident_pc_multi_owner import MultiOwner, Cart
from xgba_resident_pc_frozen_plan import ResidentHandoff
from xgba_paged_pc import make
from xgba_tardis_pair_bag_live import region
import xgba_tardis_ghost_bag as ghost

R124='2e8397becd4f1b4c0898129c76e2c4291db1ed2c0738c33c045eb4934b8a81ba'
STAGED='c22c63aa695aab82b23f230275fa92967a4e1953a6a32f3a0c65f86168b3dc73'
PRE_RETURN='49fb6e5f1bda55bbb08da117d62c9c6ee35b72d99f3f0e3273cec0ddbc2d843c'
FINAL='f2b8d163bed33c86c12a2112a6d1036409c8ffdf101b83e1d0d2a77af057525a'
LOCAL=((GG,(('balls',2,2),('key',68,1))),(RR,()))
SHARED=(('item:POKE_BALL','single-use',10),)
KEYS={'A':1,'B':2,'Start':8,'Right':16,'Up':64,'Down':128,'-':0}

def private_copy(path,raw):
    with path.open('xb') as f:f.write(raw)
    path.chmod(0o600)

def seed_from_r124(source,selectors,prior_owner,out):
    def historical(version,member):
        z=tuple(source.glob('XGBA-R'+version+'-*'))
        require(len(z)==1,'ambiguous private native receipt')
        with zipfile.ZipFile(z[0]) as f:return f.read(member)
    originals={RR:(source/'rr-original.gba').read_bytes(),
               GG:(source/'ghost-original.gba').read_bytes()}
    carts={RR:(selectors/'rr-selector.gba').read_bytes(),
           GG:(selectors/'gg-selector.gba').read_bytes()}
    bs=bindings(historical('73','native/rr-normal-evolved.sav'),
                historical('76','settled-moved.sav'),
                historical('71','guarded/evolved-normal.sav'),
                originals[RR],originals[GG],
                historical('74','rr-withdraw/withdrawn-normal.sav'),
                historical('76','ghost-withdrawn-normal.sav'))
    cart=tuple(Cart(w,originals[w],carts[w]) for w in (RR,GG))
    prior=prior_owner.read_bytes();require(digest(prior)==R124,'exact private R124 owner required')
    private_copy(out/'r124-copy.json',prior)
    original_owner=MultiOwner(out/'r124-copy.json',bs,cart,shared_bag=True)
    s,fs,sha,bag=original_owner.recover_joint()
    require(s.active==GG and s.generation==5 and sha==R124 and bag.shared==SHARED
            and bag.buckets==((GG,(('key',68,1),)),(RR,())),
            'unexpected prior owner')
    native=originals[GG]
    row=native[ghost.BASE+2*44:ghost.BASE+3*44]
    require(digest(row)=='2e52feb12c212d5e87f679522b42b1e5d1355b8c5d8f51924177585ccea32feb'
            and row[26]==3,'exact source-reviewed local Ghost Ball row required')
    raw=fs[GG];_,sections,key,arrays=ghost.slots(native,raw)
    require(arrays['balls'][0]==(4,10) and all(r==(0,0) for r in arrays['balls'][1:]),
            'unexpected prior ball pocket')
    a=bytearray(raw);at=sections[1]+ghost.FIELDS['balls'][0]+4
    struct.pack_into('<HH',a,at,2,2^key)
    put16(a,sections[1]+0xff6,checksum(a[sections[1]:sections[1]+ghost.FR_LAYOUT[1][1]]))
    new=bytes(a)
    require(ghost.capture(native,new)==(SHARED,LOCAL[0][1])
            and all(x==y or i in range(at,at+4) or i in range(sections[1]+0xff6,sections[1]+0xff8)
                    for i,(x,y) in enumerate(zip(raw,new))),
            'synthetic local fixture escaped the exact native row and checksum')
    fs[GG]=new
    seed=make(s.active,s.generation,s.boxes,s.entries,bs,tuple(
        replace(c,flash_sha=digest(new)) if c.world==GG else c for c in s.caches))
    owner=MultiOwner(out/'owner.json',bs,cart,shared_bag=True)
    require(owner.initialize(seed,fs,bag=replace(bag,buckets=LOCAL))==STAGED,
            'synthetic fixture receipt differs')
    require(prior_owner.read_bytes()==prior and original_owner.recover_joint()[2]==R124,
            'original R124 changed')
    return owner,originals,bs,cart,s.entries

class Session:
    def __init__(self,library,owner,out,entries):
        self.host=ResidentHandoff.open_recovered(library,owner,portal=True)
        self.owner=owner;self.out=out;self.entries=entries;self.frame=0;self.receipts=[]
    def drive(self,sequence):
        from PIL import Image
        for step in sequence.split(';'):
            key,n,label=step.split();n=int(n)
            while n:
                pixels,got,receipt=self.host.step_recovered(KEYS[key],n)
                require(0<got<=n,'native frame count differs')
                self.frame+=got;n-=got
                Image.frombytes('RGBA',(240,160),pixels,'raw','BGRA').convert('RGB').save(
                    self.out/f'{self.frame:06d}-{label}.png')
                if receipt:
                    self.receipts.append((label,self.frame,receipt))
                    if key!='-':break
    def audit(self,world,generation,shared,receipt=None):
        state,fl,sha,bag=self.owner.recover_joint()
        require(state.active==bag.active==world and state.generation==bag.generation==generation
                and state.entries==self.entries and bag.buckets==LOCAL and bag.shared==shared
                and self.host._current().value().route==(6 if world==RR else 3),
                'unexpected native/canonical owner')
        if receipt is not None:require(sha==receipt,'observed exact owner receipt differs')
        return state,fl,sha,bag
    def close(self):self.host.close_recovered()

def position(owner,w,raw):
    n=read(owner.profiles[w].native,owner.carts[w].original,raw)
    return n.generation,struct.unpack_from('<hhBB',raw,n.sections[1])

def accept(source,selectors,core,prior_owner,out):
    out.mkdir(mode=0o700,exist_ok=False)
    phasea=out/'phase-a';phasea.mkdir(mode=0o700)
    owner,originals,bs,cart,entries=seed_from_r124(source,selectors,prior_owner,phasea)
    library=ctypes.CDLL(str(core))
    a=Session(library,owner,phasea,entries)
    try:
        a.drive('- 1 cold')
        start=a.audit(GG,5,SHARED,STAGED)
        a.drive('Up 8 gg-face; - 30 gg-facing; Up 8 gg-walk; - 30 gg-settle; Start 8 gg-save-start; - 60 gg-save-menu;'
                'Down 8 gg-sd0; - 30 gg-sm0; Down 8 gg-sd1; - 30 gg-sm1; Down 8 gg-sd2; - 30 gg-sm2; Down 8 gg-sd3; - 30 gg-sm3;'
                'A 8 gg-ss; - 100 gg-sp; A 8 gg-syes; - 120 gg-sop; A 8 gg-soyes; - 1200 gg-sdone')
        gg_save=a.audit(GG,6,SHARED,'17f7cd88f962426ec7e78d8e7cd2a8c7b74a0fcd4289564e68dc117983f1d96c')
        require(gg_save[1][RR]==start[1][RR] and position(owner,GG,gg_save[1][GG])==(7,(25,14,3,0)),
                'ordinary Ghost Save changed peer or coordinates')
        a.drive('Up 8 gg-door; - 30 gg-dready; A 8 gg-int; - 120 gg-dia; A 8 gg-a1; - 80 gg-dia1; A 8 gg-a2; - 80 gg-routes;'
                'Down 8 gg-rd0; - 30 gg-rm0; Down 8 gg-rd1; - 30 gg-rm1; Down 8 gg-rd2; - 30 gg-rm2; Down 8 gg-rd3; - 30 gg-rm3;'
                'A 8 gg-rselect; - 80 gg-rconf; A 8 gg-ryes; - 720 rr-walkout')
        rr_arrival=a.audit(RR,7,SHARED,'449602908d9cf2640a0cce96b8e7c0bb89466ef33e11a6380f5f98bafd72059a')
        require(rr_arrival[1][GG]==gg_save[1][GG],'Ghost peer was changed in route')
        a.drive('Start 8 rr-start; - 60 rr-menu; Down 8 rr-bag-select; - 30 rr-bs; A 8 rr-bag-open; - 100 rr-bag;'
                'Right 8 rr-nextp; - 50 rr-p1; Right 8 rr-ballp; - 80 rr-balls; A 8 rr-ball-context; - 60 rr-ball-ctx;'
                'Down 8 rr-toss-option; - 30 rr-toss-menu; A 8 rr-toss; - 60 rr-qty; Down 8 rr-max; - 30 rr-qty-all;'
                'A 8 rr-toss-all; - 60 rr-toss-confirm; A 8 rr-confirm-yes; - 60 rr-tossed; A 8 rr-dismiss; - 60 rr-empty-balls;'
                'B 8 rr-close-bag; - 160 rr-field; Start 8 rr-sstart; - 60 rr-save-menu; Start 8 rr-ss2; - 60 rr-save-menu2;'
                'Down 8 rr-save-d0; - 30 rr-save-m0; Down 8 rr-save-d1; - 30 rr-save-m1; A 8 rr-save-select; - 100 rr-save-prompt;'
                'A 8 rr-save-yes; - 120 rr-save-overwrite; A 8 rr-save-overwriteyes; - 1200 rr-save-settle')
        exhausted=a.audit(RR,8,(),PRE_RETURN)
        require(exhausted[1][GG]==gg_save[1][GG] and position(owner,RR,exhausted[1][RR])==(8,(20,14,3,0))
                and ghost.slots(originals[GG],exhausted[1][GG])[3]['balls'][:2]==((4,10),(2,2))
                and region(RR).capture(originals[RR],exhausted[1][RR])==((),()),
                'RR native Toss/Save or inactive stale Ghost pocket differs')
    finally:a.close()
    # The observed consecutive same-host attempt refused before the frozen
    # owner gate; we preserve this separate known-safe checkpoint and cold
    # open it here. Do not fabricate a continuous two-hop witness.
    phaseb=out/'phase-b';phaseb.mkdir(mode=0o700)
    private_copy(phaseb/'owner.json',owner.path.read_bytes())
    second=MultiOwner(phaseb/'owner.json',bs,cart,shared_bag=True)
    b=Session(library,second,phaseb,entries)
    try:
        b.drive('- 1 cold');b.audit(RR,8,(),PRE_RETURN)
        b.drive('Up 8 rr-door; - 30 rr-dready; A 8 rr-int; - 120 rr-dia; A 8 rr-a1; - 80 rr-dia1; A 8 rr-a2; - 80 rr-routes;'
                'Down 8 rr-rd0; - 30 rr-rm0; Down 8 rr-rd1; - 30 rr-rm1; A 8 rr-rselect; - 80 rr-rconf; A 8 rr-ryes; - 720 gg-walkout')
        returned=b.audit(GG,9,(),'a7717857312c2eb71d7fe099b1d18ed6973f358a3a897cbaf976e6cd1d71e16f')
        require(returned[1][RR]==exhausted[1][RR]
                and ghost.slots(originals[GG],returned[1][GG])[3]['balls'][:3]==((2,2),(0,0),(0,0)),
                'native compacted Ghost pocket differs')
        b.drive('Start 8 gg-start; - 60 gg-menu; Down 8 gg-bd0; - 30 gg-bm0; Down 8 gg-bd1; - 30 gg-bm1; A 8 gg-open; - 100 gg-bag;'
                'Right 8 gg-1; - 50 gg-p1; Right 8 gg-2; - 80 gg-compacted-bag;'
                'B 8 gg-close-bag; - 160 gg-closed; B 8 gg-close-menu; - 40 gg-field; Down 8 gg-walk-south; - 30 gg-south;'
                'Start 8 gg-sstart; - 60 gg-save-menu; Down 8 gg-sd0; - 30 gg-sm0; Down 8 gg-sd1; - 30 gg-sm1;'
                'A 8 gg-save-select; - 100 gg-save-prompt; A 8 gg-save-yes; - 120 gg-save-overwrite; A 8 gg-save-overwriteyes; - 1200 gg-save-settle')
        final=b.audit(GG,10,(),FINAL)
        require(final[1][RR]==exhausted[1][RR] and position(second,GG,final[1][GG])==(8,(25,15,3,0)),
                'ordinary returned Ghost Save changed inactive peer or coordinates')
    finally:b.close()
    phasec=out/'phase-c';phasec.mkdir(mode=0o700)
    private_copy(phasec/'owner.json',second.path.read_bytes())
    last=MultiOwner(phasec/'owner.json',bs,cart,shared_bag=True)
    c=Session(library,last,phasec,entries)
    try:
        c.drive('- 1 cold; Start 8 cold-start; - 60 cold-menu; Down 8 cold-d0; - 30 cold-m0; Down 8 cold-d1; - 30 cold-m1; A 8 cold-open; - 100 cold-bag;'
                'Right 8 cold-p1; - 50 cold-mp1; Right 8 cold-p2; - 80 cold-ghost-ball')
        require(c.audit(GG,10,(),FINAL)==final and not c.receipts,'cold native Bag changed canonical receipt')
    finally:c.close()
    require(last.recover_joint()==final and digest(prior_owner.read_bytes())==R124,'original or cold receipt changed')
    return dict(schema='xgba-r125-native-compaction',prior=R124,staged=STAGED,
                pre_return=PRE_RETURN,final=FINAL,first_session=a.receipts,
                second_session=b.receipts,third_session=c.receipts,
                cold_checkpoint_unchanged=True,continuous_two_hop=False,
                staging='explicit local Ghost Ball fixture, not native pickup')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','selectors','core','prior_owner','out'):p.add_argument(name,type=Path)
    args=p.parse_args()
    print(json.dumps(accept(args.source,args.selectors,args.core,args.prior_owner,args.out),indent=2))
