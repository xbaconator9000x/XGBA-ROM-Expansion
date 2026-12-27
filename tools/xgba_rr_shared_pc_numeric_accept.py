"""Private silent R105 player-operated native PC page acceptance.

R105 exact decimal selector with 1000 potential logical boxes.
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
from xgba_rr_shared_pc_numeric_request import Receiver,gate
from xgba_rr_shared_pc_named import box_name,NAME_OFFSET,NAME_BYTES

def accept(base,core,path,donors,cancel_only=False,cold_only=False):
    def z(name,member):
        with zipfile.ZipFile(base/name) as q:return q.read(member)
    prior=z('XGBA-R73-evolved-return-private.zip','native/rr-normal-evolved.sav')
    settled=z('XGBA-R76-native-boxed-private.zip','settled-moved.sav')
    g=z('XGBA-R71-foreign-evolution-private.zip','guarded/evolved-normal.sav')
    w=z('XGBA-R74-native-pc-private.zip','rr-withdraw/withdrawn-normal.sav')
    f=z('XGBA-R76-native-boxed-private.zip','ghost-withdrawn-normal.sav')
    r=(donors/'rr.exact.gba').read_bytes();gg=(donors/'ghost.exact.gba').read_bytes()
    cand=(base/'carts/rr-numeric.private.gba').read_bytes()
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
    receiver=Receiver()
    def begin():
        n.drive('a8 -150 a8 -120 d8 -60 a8 -150 a8 -120')
        receiver.arm(s,bs,cand,n)
        try:receiver.consume(s,bs,r,cand,n,pub)
        except ValueError:pass
        else:raise AssertionError('open selector accepted')
    def select(page):
        begin()
        if page=='next':n.drive('d8 -60 a8 -150 a8 -120')
        elif page=='previous':n.drive('d8 -60 d8 -60 a8 -150 a8 -120')
        elif page==1000:n.drive('d8 -60 d8 -60 d8 -60 a8 -150 a8 -120')
        else:
            n.drive('a8 -150 a8 -120')
            for digit in map(int,f'{page:03d}'):
                if digit>=5:
                    n.drive(('d8 -60 '*5)+'a8 -150 a8 -120')
                    digit-=5
                n.drive(('d8 -60 '*digit)+'a8 -150 a8 -120')
        for _ in range(30):
            n.drive('-120')
            if n.lcd_hash()==FIELD_LCD:break
        print('closed',n.lcd_hash(),n.ram(0x020370b8,4).hex(),flush=True)
    def apply(page):
        nonlocal s
        select(page);s,proof=receiver.consume(s,bs,r,cand,n,pub);history.append(proof)
        if page not in ('next','previous'):
            require(s.cache(RR).page==page-1,'numeric selection mismatch')
        require(read(ps[RR],r,n.flash()).storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES]==box_name(s.cache(RR).page),'native title mismatch')
        require(recover(path,bs)==(s,h),'durable canonical page mismatch')
    def openpc():
        n.drive('a8 -150 a8 -120 a8 -150')
        print('normal route',n.lcd_hash(),flush=True)
        n.drive('a1 -24 a1 -120 a1 -24 a1 -100 a8 -120 r8 -30')
        history[-1]['opened_native_pc_lcd_sha']=n.lcd_hash()
        print('opened PC',n.lcd_hash(),flush=True)
        n.shot(base/'screens'/f'r105-box-{s.cache(RR).page+1}.png')
    def closepc():
        for _ in range(30):
            n.drive('b1 -100')
            if n.lcd_hash()==FIELD_LCD:break
        gate(n,cand)
    try:
        if cancel_only:
            # Cancel using actual B, not a synthetic scratch value.
            n.drive('a8 -150 a8 -120 d8 -60 a8 -150 a8 -120')
            receiver.arm(s,bs,cand,n);cancel_sha=h;cancel_flash=n.flash()
            n.drive('b8 -240')
            for _ in range(10):
                n.drive('-120')
                if n.lcd_hash()==FIELD_LCD:break
            cancelled,proof=receiver.consume(s,bs,r,cand,n,pub)
            require(cancelled==s and proof is None and h==cancel_sha and n.flash()==cancel_flash,
                    'native cancel mutated ownership')
            try:receiver.consume(s,bs,r,cand,n,pub)
            except ValueError:pass
            else:raise AssertionError('replayed selector accepted')
            for invalid in ('previous',1000,0):
                select(invalid);old_flash=n.flash();old_h=h
                try:receiver.consume(s,bs,r,cand,n,pub)
                except ValueError as exc:
                    require('outside canonical capacity' in str(exc),'unexpected invalid selection failure')
                else:raise AssertionError('invalid native selection accepted')
                require(n.flash()==old_flash and h==old_h,'invalid selector mutated ownership')
            return dict(schema='xgba-paged-pc-native-selector-guards-r105',
                        native_cancel_unchanged=True,replayed_selector_refused=True,
                        actual_native_out_of_bounds_refused=['previous at Box1',1000,0])
        if cold_only:
            apply(111);openpc()
        else:
            apply(37);openpc();closepc()
            apply(111);openpc();closepc()
            apply('next');openpc();closepc()
            apply('previous');openpc()
        n.drive('a8 -60 a8 -100');closepc()
        require(n.ram(0x02024029,1)==b'\x02','native withdrawal did not settle on PC exit')
        select(1)
        try:receiver.consume(s,bs,r,cand,n,pub)
        except ValueError:pass
        else:raise AssertionError('unsaved native withdraw accepted')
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
        if cold_only:
            n.close();n=NativeSession(core,cand,v);n.drive(BOOT)
            for _ in range(30):
                n.drive('-120')
                if n.ram(0x030030f0,8)==FIELD_CB and n.lcd_hash()==FIELD_LCD:break
            require(n.ram(0x02024029,1)==b'\x02','cold native party count drift')
            require(n.flash()==v,'cold Continue changed native Flash')
            pc=int.from_bytes(n.ram(0x03005010,4),'little')
            require(n.ram(pc,len(actual.storage))==actual.storage,'cold native full PC storage drift')
            name=n.ram(pc+NAME_OFFSET,NAME_BYTES)
            require(name==box_name(110),'cold native logical title drift')
            require(observe(read(ps[RR],r,n.flash()),bs,after.cache(RR).observed)==after.cache(RR).observed,
                    'cold native canonical owners drift')
            openpc()
            return dict(schema='xgba-paged-pc-native-cold-r105',normal_save_sha=digest(v),
                native_generation=actual.generation,cold_continue=True,cold_title='Box111',
                cold_header_lcd_sha=n.lcd_hash(),native_party_count=2,canonical_owner_count=len(after.entries),
                no_duplicate=True)
        require([x['native_slots'] for x in history]==[[],[1],[],[1]],'wrong native page sequence')
        require([x['page'] for x in history]==[36,110,111,110],'wrong logical sequence')
        return dict(schema='xgba-paged-pc-native-numeric-r105',native_switches=history,
            menu_open_refused=True,
            unsaved_withdraw_refused=True,normal_native_save_generation=actual.generation,
            normal_native_save_sha=digest(v),final_canonical_positions=[[x.position.kind,x.position.index] for x in after.entries],
            canonical_owners=len(after.entries),canonical_recovery=True,initial_mounts=1,native_resets=0,
            native_page_label_changed=True,player_native_page_selector=True)
    finally:n.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('private_receipts_directory',type=Path);p.add_argument('core',type=Path);p.add_argument('donors',type=Path);p.add_argument('--cancel-only',action='store_true');p.add_argument('--cold-only',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='xgba-r101-private-') as d:
        print(json.dumps(accept(a.private_receipts_directory,a.core,Path(d)/'ledger.json',a.donors,a.cancel_only,a.cold_only),indent=2))
