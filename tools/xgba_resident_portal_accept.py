"""Opt-in R122 real paired portal acceptance using previously authorized test inputs.

No original game assets, ROMs, saves, or screenshots are included in this
repository. The provided output directory must be new and private; the
native fixture remains local. This only proves the specific two-world pair.
"""
import argparse,ctypes,json,struct,zipfile
from pathlib import Path
from xgba_shared_pc_rr_ghost import RR,GG,bindings
from xgba_shared_pc_ledger import initialize,read,digest,require
from xgba_paged_pc import migrate_v1
from xgba_resident_pc_multi_owner import MultiOwner,Cart
from xgba_resident_pc_frozen_plan import ResidentHandoff
from xgba_resident_pc_coordinator import reviewed

def accept(source,selectors,core,out,*,save=False):
    out.mkdir(mode=0o700,exist_ok=False)
    def z(version,member):
        rows=tuple(source.glob('XGBA-R'+version+'-*'));require(len(rows)==1,'ambiguous private native receipt')
        with zipfile.ZipFile(rows[0]) as f:return f.read(member)
    prior=z('73','native/rr-normal-evolved.sav');settled=z('76','settled-moved.sav')
    ghost=z('71','guarded/evolved-normal.sav');withdrawn=z('74','rr-withdraw/withdrawn-normal.sav')
    final=z('76','ghost-withdrawn-normal.sav');gpal=z('76','ghost-boxed-normal.sav')
    require(digest(gpal)=='2032e92991ad54bb38fbf16d9d0ebf68b7b228c59565a7757c59220745e036c7','exact prior native Ghost Pallet save required')
    original={RR:(source/'rr-original.gba').read_bytes(),GG:(source/'ghost-original.gba').read_bytes()}
    cart={RR:(selectors/'rr-selector.gba').read_bytes(),GG:(selectors/'gg-selector.gba').read_bytes()}
    bs=bindings(prior,settled,ghost,original[RR],original[GG],withdrawn,final)
    ps={w:reviewed(w).native for w in (RR,GG)};flash={RR:prior,GG:gpal}
    snaps={w:read(ps[w],original[w],flash[w]) for w in (RR,GG)}
    s=migrate_v1(initialize(GG,tuple(snaps.values()),bs),bs,ps,120)
    owner=MultiOwner(out/'owner.json',bs,tuple(Cart(w,original[w],cart[w]) for w in (RR,GG)),shared_bag=True)
    seed=owner.initialize(s,flash);library=ctypes.CDLL(str(core));host=ResidentHandoff.open_recovered(library,owner,portal=True)
    from PIL import Image  # opt-in local native LCD proof, no video/audio export
    frame=0; receipts=[]
    def run(keys,frames,label):
        nonlocal frame
        while frames:
            raw,n,receipt=host.step_recovered(keys,frames);frame+=n;frames-=n
            Image.frombytes('RGBA',(240,160),raw,'raw','BGRA').convert('RGB').save(out/f'{frame:06d}-{label}.png')
            if receipt:
                receipts.append((label,frame,receipt))
                if keys:break
    try:
        run(0,1,'initial')
        steps=[(64,8,'up'),(0,30,'neutral'),(1,8,'interact'),(0,120,'dialogue'),(1,8,'a1'),(0,80,'dialogue1'),(1,8,'a2'),(0,80,'menu')]
        steps.extend(x for i in range(4) for x in ((128,8,f'down{i}'),(0,30,f'menu{i}')))
        steps.extend(((1,8,'select'),(0,80,'confirm'),(1,8,'yes'),(0,720,'travel')))
        for keys,n,label in steps:run(keys,n,label)
        current,fl,sha,bag=owner.recover_joint()
        require(current.active==RR and current.generation==1 and current.entries==s.entries and host._current().value().route==6 and len(receipts)==1,'actual portal did not publish one unchanged canonical collection')
        transfer=dict(generation=current.generation,receipt=sha,flash={w:digest(f) for w,f in fl.items()},native_route=6,logical_owners=len(current.entries))
        if save:
            for keys,n,label in ((128,8,'walk-down'),(0,30,'settled'),(8,8,'start'),(0,60,'start-menu')):run(keys,n,label)
            for i in range(3):run(128,8,f'save-down{i}');run(0,30,f'save-menu{i}')
            for keys,n,label in ((1,8,'save-select'),(0,100,'save-prompt'),(1,8,'save-yes'),(0,120,'overwrite-prompt'),(1,8,'overwrite-yes'),(0,1200,'save-settle')):run(keys,n,label)
            current,fl,sha,bag=owner.recover_joint()
            require(current.active==RR and current.generation==2 and len(receipts)==2 and fl[GG]==flash[GG] and current.entries==s.entries,'ordinary Save did not publish exactly once')
            snap=read(ps[RR],original[RR],fl[RR]);position=struct.unpack_from('<hhBB',snap.flash,snap.sections[1]);require(snap.generation==6 and position!=(20,14,3,0),'ordinary native Save not at new location')
            saved=dict(generation=current.generation,native_generation=snap.generation,position=position,receipt=sha,flash_sha=digest(snap.flash))
        else:saved=None
    finally:host.close_recovered()
    # Independently mount the published owner, including the active saved
    # field outside the portal when the native Save sequence ran. This
    # intentionally leaves the dormant peer at its reviewed Pallet board.
    expected=owner.recover_joint()
    again=ResidentHandoff.open_recovered(library,owner,portal=True)
    try:
        require(again._current().value().route==6 and owner.recover_joint()==expected,'cold destination receipt or mirrors differ')
        raw,n,receipt=again.step_recovered(0,1)
        require(n==1 and receipt is None and owner.recover_joint()==expected,'cold native idle changed the published checkpoint')
        Image.frombytes('RGBA',(240,160),raw,'raw','BGRA').convert('RGB').save(out/'cold-recovered.png')
    finally:again.close_recovered()
    require(owner.recover_joint()==expected,'cold close changed the published checkpoint')
    return dict(schema='xgba-r123-native-paired-portal',seed=seed,transfer=transfer,ordinary_save=saved,exact_pallet_cold_reopen=not save,exact_off_portal_cold_reopen=save,cold_owner_unchanged=True,receipts=receipts)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source','selectors','core','out'):p.add_argument(n,type=Path)
    p.add_argument('--save',action='store_true');a=p.parse_args()
    print(json.dumps(accept(a.source,a.selectors,a.core,a.out,save=a.save),indent=2))
