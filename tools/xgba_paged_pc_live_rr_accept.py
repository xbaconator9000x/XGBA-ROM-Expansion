"""Private silent R101 actual one-core PC page acceptance.

Reconstructed from the successful native harness after cloud reset.
Prior authorized archives and pinned candidate required; JSON only, no
native files or images exported. Durable test store uses a private temp dir.
"""
import argparse,tempfile,zipfile,json
from pathlib import Path
from xgba_paged_pc import *
from xgba_shared_pc_rr_ghost import RR,GG,profiles,bindings
from xgba_shared_pc_ledger import initialize
from xgba_paged_pc_live_rr import *
from xgba_rr_held_xp_battle import NativeSession,BOOT
from xgba_rr_boxed_save_guard import audit

def accept(base,core,path):
    def z(name,member):
        with zipfile.ZipFile(base/name) as q:return q.read(member)
    prior=z('XGBA-R73-evolved-return-private.zip','native/rr-normal-evolved.sav')
    settled=z('XGBA-R76-native-boxed-private.zip','settled-moved.sav')
    g=z('XGBA-R71-foreign-evolution-private.zip','guarded/evolved-normal.sav')
    w=z('XGBA-R74-native-pc-private.zip','rr-withdraw/withdrawn-normal.sav')
    f=z('XGBA-R76-native-boxed-private.zip','ghost-withdrawn-normal.sav')
    r=(base/'rr.exact.gba').read_bytes();gg=(base/'ghost.exact.gba').read_bytes()
    cand=(base/'carts/rr-scoped.gba').read_bytes()
    ps=profiles();bs=bindings(prior,settled,g,r,gg,w,f)
    before=read(ps[RR],r,settled)
    old=initialize(RR,(before,read(ps[GG],gg,g)),bs)
    s=migrate_v1(old,bs,ps,120)
    row=next(x for x in s.entries if x.position.kind=='box')
    s=relocate(s,row.identity,Logical('box',3301),bs,s.generation)
    h=publish(path,s,bs,expected_sha=None)
    # One core mount. No reset, load, or remount between page commands,
    # native withdrawal, ordinary Save and canonical reconciliation.
    n=NativeSession(core,cand,settled);n.drive(BOOT);history=[]
    def pub(state):
        nonlocal h
        h=publish(path,state,bs,expected_sha=h)
    def apply(page):
        nonlocal s
        req=issue(s,bs,page);s,proof=execute(s,bs,req,r,cand,n,pub);history.append(proof)
        require(recover(path,bs)==(s,h),'durable canonical page mismatch')
        return req
    def openpc():
        n.drive('a8 -100 a1 -24 a1 -120 a1 -24 a1 -100 a8 -120 r8 -30')
        history[-1]['opened_native_pc_lcd_sha']=n.lcd_hash()
    def closepc():
        for _ in range(10):
            n.drive('b1 -100')
            if n.lcd_hash()==FIELD_LCD:break
        field_aliases(n,cand)
    def refused(req,callback):
        oldf=n.flash();oldram=n.ram(RAM_BASE,RAM_BYTES);oldh=h
        try:execute(s,bs,req,r,cand,n,callback)
        except ValueError:pass
        else:raise AssertionError('unexpected unsafe page command success')
        require(n.flash()==oldf and n.ram(RAM_BASE,RAM_BYTES)==oldram and h==oldh,'unsafe page command mutated state')
    try:
        req0=apply(0);refused(req0,pub);openpc()
        refused(issue(s,bs,110),pub);closepc()
        def fail(_):raise ValueError('injected publication failure')
        refused(issue(s,bs,110),fail)
        apply(110);openpc();closepc()
        apply(0);openpc();closepc()
        apply(110);openpc()
        n.drive('a8 -60 a8 -100');closepc()
        require(n.ram(0x02024029,1)==b'\x02','native withdrawal did not settle on PC exit')
        refused(issue(s,bs,0),pub)
        n.drive('s8 -60 d8 -20 d8 -20 d8 -20 a8 -80 a8 -100 a8 -900')
        for _ in range(25):
            n.drive('-240');v=n.flash();rawram=n.ram(RAM_BASE,RAM_BYTES)
            try:ok=audit(r,v,rawram)['safe'] and read(ps[RR],r,v).generation>before.generation
            except ValueError:ok=False
            if ok:
                n.drive('-240')
                if n.flash()==v:break
        else:raise AssertionError('ordinary native Save did not settle')
        actual=read(ps[RR],r,v);after=reconcile_native(s,ps[RR],bs,r,actual,s.generation);pub(after)
        require(len(after.entries)==2 and next(x.position.kind for x in after.entries if x.identity==row.identity)=='party'
                and recover(path,bs)==(after,h),'canonical native withdrawal recovery mismatch')
        require([x['native_slots'] for x in history]==[[],[1],[],[1]],'wrong native page sequence')
        return dict(schema='xgba-paged-pc-live-r101',native_switches=history,
            menu_open_refused=True,stale_request_refused=True,publication_failure_exact_rollback=True,
            unsaved_withdraw_refused=True,normal_native_save_generation=actual.generation,
            normal_native_save_sha=digest(v),final_canonical_positions=[[x.position.kind,x.position.index] for x in after.entries],
            canonical_owners=len(after.entries),canonical_recovery=True,initial_mounts=1,native_resets=0,
            native_page_label_changed=False,player_native_page_selector=False)
    finally:n.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('private_receipts_directory',type=Path);p.add_argument('core',type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='xgba-r101-private-') as d:
        print(json.dumps(accept(a.private_receipts_directory,a.core,Path(d)/'ledger.json'),indent=2))
