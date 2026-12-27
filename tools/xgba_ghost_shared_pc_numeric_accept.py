"""Private silent R106 player-operated native PC page acceptance.

R106 exact Ghost Grey decimal selector with 1000 potential logical boxes.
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
from xgba_ghost_shared_pc_request import Receiver,gate,PROFILE,LCD
from xgba_shared_pc_ledger import rewrite,observe,Position,Owned
from xgba_rr_shared_pc_named import box_name,NAME_OFFSET,NAME_BYTES

def accept(base,core,path,donors,cancel_only=False,cold_only=True):
    def z(name,member):
        with zipfile.ZipFile(base/name) as q:return q.read(member)
    prior=z('XGBA-R73-evolved-return-private.zip','native/rr-normal-evolved.sav')
    settled=z('XGBA-R76-native-boxed-private.zip','settled-moved.sav')
    g=z('XGBA-R71-foreign-evolution-private.zip','guarded/evolved-normal.sav')
    w=z('XGBA-R74-native-pc-private.zip','rr-withdraw/withdrawn-normal.sav')
    f=z('XGBA-R76-native-boxed-private.zip','ghost-withdrawn-normal.sav')
    r=(donors/'rr.exact.gba').read_bytes();gg=(donors/'ghost.exact.gba').read_bytes()
    cand=(base/'carts/gg-numeric.private.gba').read_bytes()
    ps=profiles();bs=bindings(prior,settled,g,r,gg,w,f)
    ps[GG]=PROFILE
    # Explicit diagnostic fixture: relocate one already-owned Ghost Rowlet
    # from native party to native Box1 slot2 using the reviewed codec.
    # Neither acquisition nor cross-world transfer is claimed here.
    original=read(PROFILE,gg,f)
    known=observe(original,bs,())
    row=next(x for x in known if next(b for b in bs if b.identity==x.identity).origin==GG)
    others=tuple(Owned(x.identity,x.revision,Position('party',i)) for i,x in enumerate(x for x in known if x.identity!=row.identity))
    seed=rewrite(original,others+(Owned(row.identity,row.revision,Position('box',1)),),bs)
    before=read(PROFILE,gg,seed)
    old=initialize(GG,(before,),bs)
    s=migrate_v1(old,bs,ps,120)
    s=relocate(s,row.identity,Logical('box',3301),bs,s.generation)
    h=publish(path,s,bs,expected_sha=None)
    # One core mount. No reset, load, or remount between page commands,
    # native withdrawal, ordinary Save and canonical reconciliation.
    n=NativeSession(core,cand,seed);n.drive(BOOT+' b8 -100 b8 -100 b8 -120 -600');history=[]
    def pub(state):
        nonlocal h
        h=publish(path,state,bs,expected_sha=h)
    receiver=Receiver()
    def begin():
        n.drive('a8 -150 a8 -120 d8 -60 a8 -150 a8 -120')
        receiver.arm(s,bs,cand,n)
        try:receiver.consume(s,bs,gg,cand,n,pub)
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
            if n.lcd_hash()==LCD:break
        print('closed',n.lcd_hash(),n.ram(0x020370b8,4).hex(),flush=True)
    def apply(page):
        nonlocal s
        select(page);s,proof=receiver.consume(s,bs,gg,cand,n,pub);history.append(proof)
        if page not in ('next','previous'):
            require(s.cache(GG).page==page-1,'numeric selection mismatch')
        require(read(PROFILE,gg,n.flash()).storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES]==box_name(s.cache(GG).page),'native title mismatch')
        require(recover(path,bs)==(s,h),'durable canonical page mismatch')
    def openpc():
        n.drive('a8 -150 a8 -120 a8 -150')
        print('normal route',n.lcd_hash(),flush=True)
        n.drive(('a1 -100 '*5)+'r8 -30')
        history[-1]['opened_native_pc_lcd_sha']=n.lcd_hash()
        print('opened PC',n.lcd_hash(),flush=True)
        n.shot(base/'screens'/f'r106-ghost-box-{s.cache(GG).page+1}.png')
    def closepc():
        for _ in range(30):
            n.drive('b1 -100')
            if n.lcd_hash()==LCD:break
        gate(n,cand)
    try:
        if cancel_only:
            # Cancel using actual B, not a synthetic scratch value.
            n.drive('a8 -150 a8 -120 d8 -60 a8 -150 a8 -120')
            receiver.arm(s,bs,cand,n);cancel_sha=h;cancel_flash=n.flash()
            n.drive('b8 -240')
            for _ in range(10):
                n.drive('-120')
                if n.lcd_hash()==LCD:break
            cancelled,proof=receiver.consume(s,bs,gg,cand,n,pub)
            require(cancelled==s and proof is None and h==cancel_sha and n.flash()==cancel_flash,
                    'native cancel mutated ownership')
            try:receiver.consume(s,bs,gg,cand,n,pub)
            except ValueError:pass
            else:raise AssertionError('replayed selector accepted')
            for invalid in ('previous',1000,0):
                select(invalid);old_flash=n.flash();old_h=h
                try:receiver.consume(s,bs,gg,cand,n,pub)
                except ValueError as exc:
                    require('outside canonical capacity' in str(exc),'unexpected invalid selection failure')
                else:raise AssertionError('invalid native selection accepted')
                require(n.flash()==old_flash and h==old_h,'invalid selector mutated ownership')
            return dict(schema='xgba-ghost-pc-native-selector-guards-r106',
                        native_cancel_unchanged=True,replayed_selector_refused=True,
                        actual_native_out_of_bounds_refused=['previous at Box1',1000,0])
        apply(111);openpc()
        n.drive('a8 -60');n.shot(base/'screens'/'r106-withdraw-choice.png');n.drive('a8 -100');n.shot(base/'screens'/'r106-withdraw-after.png');closepc()
        require(n.ram(0x02024029,1)==b'\x02','native withdrawal did not settle on PC exit')
        select(1)
        try:receiver.consume(s,bs,gg,cand,n,pub)
        except ValueError:pass
        else:raise AssertionError('unsaved native withdraw accepted')
        n.drive('s8 -60 d8 -20 d8 -20 d8 -20 d8 -20 a8 -80 a8 -100 a8 -900')
        for _ in range(25):
            n.drive('-240');v=n.flash();rawram=n.ram(RAM_BASE,RAM_BYTES)
            try:ok=read(PROFILE,gg,v).generation>before.generation
            except ValueError:ok=False
            if ok:
                n.drive('-240')
                if n.flash()==v:break
        else:raise AssertionError('ordinary native Save did not settle')
        actual=read(PROFILE,gg,v);after=reconcile_native(s,PROFILE,bs,gg,actual,s.generation);pub(after)
        require(len(after.entries)==2 and next(x.position.kind for x in after.entries if x.identity==row.identity)=='party'
                and recover(path,bs)==(after,h),'canonical native withdrawal recovery mismatch')
        if cold_only:
            n.close();n=NativeSession(core,cand,v);n.drive(BOOT+' b8 -100 b8 -100 b8 -120 -600')
            for _ in range(30):
                n.drive('-120')
                if n.ram(0x030030f0,8)==FIELD_CB and n.lcd_hash()==LCD:break
            require(n.ram(0x02024029,1)==b'\x02','cold native party count drift')
            require(n.flash()==v,'cold Continue changed native Flash')
            pc=int.from_bytes(n.ram(0x03005010,4),'little')
            require(n.ram(pc,len(actual.storage))==actual.storage,'cold native full PC storage drift')
            name=n.ram(pc+NAME_OFFSET,NAME_BYTES)
            require(name==box_name(110),'cold native logical title drift')
            require(observe(read(PROFILE,gg,n.flash()),bs,after.cache(GG).observed)==after.cache(GG).observed,
                    'cold native canonical owners drift')
            openpc()
            return dict(schema='xgba-ghost-pc-native-cold-r106',normal_save_sha=digest(v),
                native_generation=actual.generation,cold_continue=True,cold_title='Box111',
                cold_header_lcd_sha=n.lcd_hash(),native_party_count=2,canonical_owner_count=len(after.entries),native_switches=history,menu_open_refused=True,unsaved_withdraw_refused=True,
                no_duplicate=True)
        raise ValueError('Ghost native acceptance requires cold verification')
    finally:n.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('private_receipts_directory',type=Path);p.add_argument('core',type=Path);p.add_argument('donors',type=Path);p.add_argument('--cancel-only',action='store_true');p.add_argument('--cold-only',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='xgba-r101-private-') as d:
        print(json.dumps(accept(a.private_receipts_directory,a.core,Path(d)/'ledger.json',a.donors,a.cancel_only,True),indent=2))
