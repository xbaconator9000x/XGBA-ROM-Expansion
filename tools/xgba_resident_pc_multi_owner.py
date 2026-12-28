"""R113 single durable owner for paged PC and narrowly scoped travel.

All registered native Flash mirrors participate in one CAS checkpoint.
An inactive mirror is never an authoritative owner. No legacy TARDIS
state.json is read or written. This is the owner/transaction layer, not
a C/JNI routing adapter; the caller must have frozen both native cores.
"""
from dataclasses import dataclass, asdict, replace
from pathlib import Path
import json, os, stat, tempfile, struct
from xgba_resident_pc_coordinator import Checkpoint, binding_pin, check_snapshot, reviewed, gg, rr, RR, GG
from xgba_paged_pc import make, encode, decode, stable, _unique, project, reconcile_native, DurabilityUncertain
from xgba_shared_pc_ledger import read, observe, digest, require, FLASH
from xgba_rr_shared_pc_named import NAME_OFFSET, NAME_BYTES, box_name
from xgba_shared_pc_live import plan, apply_bytes, compose, Change

from regional_bag import RegionalLedger, project as bag_project, reconcile as bag_reconcile
from xgba_tardis_machine_bag import _ledger, _ledger_rows
from xgba_tardis_pair_bag_live import region, live_read, plan as bag_plan
import xgba_resident_hns_dormant as hns

SCHEMA='xgba-resident-multi-owner-v1'
BAG_SCHEMA='xgba-resident-multi-owner-bag-v2'
DORMANT_HNS_SCHEMA='xgba-resident-multi-owner-bag-v3-hns-dormant'
MAX_BYTES=36*1024*1024

@dataclass(frozen=True)
class Cart:
    world:str
    original:bytes
    selector:bytes

class MultiOwner(Checkpoint):
    """Use through world-specific handles, never parallel single-world files."""
    def __init__(self,path,bindings,carts,*,shared_bag=False,allow_dormant_hns=False):
        self.path=Path(path)
        self.bindings=tuple(bindings)
        self.carts={c.world:c for c in carts}
        require(type(allow_dormant_hns)==bool and (not allow_dormant_hns or shared_bag is True),
                'explicit shared dormant H&S mode required')
        self.dormant_hns=allow_dormant_hns
        require(len(self.carts)==len(carts) and set(self.carts)==({RR,GG,hns.HNS} if self.dormant_hns else {RR,GG}),
                'exact reviewed two-world or explicit dormant H&S registry required')
        self.profiles={}
        for w,c in self.carts.items():
            require(type(c)==Cart and type(c.original)==type(c.selector)==bytes,'exact cartridge bytes required')
            if w==hns.HNS:
                self.profiles[w]=hns.reviewed(c.original,c.selector)
                continue
            p=reviewed(w,digest(c.selector))
            require(p.cart_sha==digest(c.selector) and p.cart_sha!=gg.ORIGIN_CART,
                    'origin-only or unknown selector cannot participate in multi-world ownership')
            self.profiles[w]=p
        self.identity=dict(binding_sha=binding_pin(self.bindings),
                           carts={w:[digest(c.original),digest(c.selector)] for w,c in self.carts.items()})

        require(type(shared_bag)==bool,'explicit shared bag mode required')
        self.shared_bag=shared_bag
        if shared_bag:
            self.identity['bag_registry']=digest(stable({w:asdict(hns.PROFILE if w==hns.HNS else region(w).PROFILE) for w in sorted(self.carts)}))
            if self.dormant_hns:self.identity['hns_dormant_seed']=hns.SEED_SHA

    def _schema(self):
        return DORMANT_HNS_SCHEMA if self.dormant_hns else BAG_SCHEMA if self.shared_bag else SCHEMA

    def register_dormant_hns(self, pair, expected_sha, flash):
        """Atomically expand one closed owner at its existing private path.
        The old reader refuses the new schema, not a second live owner.
        Retain a separately archived byte-exact prior checkpoint for recovery.
        """
        require(self.dormant_hns and type(pair)==MultiOwner and pair.shared_bag and not pair.dormant_hns
                and self.path==pair.path and self.bindings==pair.bindings and
                all(self.carts[w]==pair.carts[w] for w in (RR,GG)), 'incompatible paired owner registry')
        with pair._lock():
            s,flashes,sha,bag=pair._read_joint()
            require(sha==expected_sha,'stale paired owner migration')
            c=self.carts[hns.HNS]
            cache=hns.cache(c.original,flash,s.generation)
            out=make(s.active,s.generation,s.boxes,s.entries,self.bindings,(*s.caches,cache))
            merged=replace(bag,buckets=tuple(sorted((*bag.buckets,(hns.HNS,())))))
            # The existing pair lock is the identical destination lock.
            # The one rename atomically retires the old two-world schema.
            return self._write_locked(out,{**flashes,hns.HNS:flash},merged)

    def _seed_bag(self,state,flashes):
        captures={w:((),()) if w==hns.HNS else region(w).capture(c.original,flashes[w]) for w,c in self.carts.items()}
        return RegionalLedger(captures[state.active][0],tuple((w,captures[w][1]) for w in sorted(captures)),state.active,state.generation)

    def _validate_bag(self,s,flashes,bag):
        if not self.shared_bag:
            require(bag is None,'PC-only owner cannot accept a regional bag');return
        require(type(bag)==RegionalLedger and bag.active==s.active and type(bag.generation)==int
                and bag.generation==s.generation,'shared PC/bag owner or generation differs')
        require(bag.shared==_ledger_rows(_ledger(bag.shared)),'noncanonical shared bag ordering')
        require(tuple(w for w,_ in bag.buckets)==tuple(sorted(self.carts)),'regional bag topology differs')
        for w,c in self.carts.items():
            if w==hns.HNS:
                require(s.active!=w and dict(bag.buckets)[w]==(),'H&S dormant regional bucket differs')
                continue
            adapter=region(w);projection,local=bag_project(bag,adapter.PROFILE)
            visible,observed_local=adapter.capture(c.original,flashes[w])
            require(observed_local==local,'native regional bag custody differs')
            if w==s.active:
                require(visible==tuple(x for x in projection.ledger if x not in projection.escrow),
                        'active shared bag mirror differs')

    def _bag_witness(self,world,raw):
        ew,iw,fl=0x40000,0x8000,0x20000
        require(type(raw)==bytes and len(raw)==ew+iw+fl+240*160*3,'invalid paired bag snapshot geometry')
        c=self.carts[world]
        flash=raw[ew+iw:ew+iw+fl]
        # The reviewed numeric selector uses the exact original native
        # callbacks/SaveBlock pointers. Build the existing immutable witness.
        snapshot=b'XGBS'+bytes.fromhex(digest(c.selector))+bytes.fromhex(digest(flash))+raw[ew+0x5008:ew+0x5010]+raw[ew+0x30f0:ew+0x30f8]+raw[:ew]
        return flash,snapshot

    def verify_bag_snapshot(self,world,raw,*,portal=False):
        """Authenticate full live pocket arrays before committing a bag owner."""
        require(world in (RR,GG),'H&S dormant native bag snapshots are not reviewed')
        if self.shared_bag:
            flash,witness=self._bag_witness(world,raw)
            live_read(world,self.carts[world].original,flash,witness,allow_pc_selector=True,portal=portal,allow_selector_portal=portal)

    def _validate(self,s,flashes):
        require(set(flashes)==set(self.carts)=={c.world for c in s.caches},
                'all native mirrors must be paired')
        require(s.active in (RR,GG),'H&S dormant world cannot activate')
        for w,p in self.profiles.items():
            c=self.carts[w];raw=flashes[w];cached=s.cache(w)
            if w==hns.HNS:
                require(cached==hns.cache(c.original,raw,cached.epoch),'H&S dormant cache differs')
                continue
            require(type(raw)==bytes and len(raw)==FLASH and cached.capacity==p.native.slots
                    and cached.flash_sha==digest(raw),'native mirror checksum/capacity drift')
            snap=read(p.native,c.original,raw)
            require(snap.generation==cached.native_generation
                    and snap.storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES]==box_name(cached.page)
                    and observe(snap,self.bindings,cached.observed)==cached.observed,
                    'native mirror identity or page drift')
        w=s.active; c=self.carts[w]
        check_snapshot(s,self.bindings,self.profiles[w],c.original,c.selector,flashes[w])

    def _data(self,s,flashes,bag=None):
        self._validate(s,flashes);self._validate_bag(s,flashes,bag)
        p=dict(schema=self._schema(),**self.identity,store=json.loads(encode(s,self.bindings)),
               flashes={w:f.hex() for w,f in flashes.items()})
        if self.shared_bag:p['bag']=asdict(bag)
        raw=stable(dict(payload=p,sha256=digest(stable(p))))+b'\n'
        require(len(raw)<=MAX_BYTES,'multi-world checkpoint exceeds size limit')
        return raw

    def _read_joint(self):
        info=self.path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid()
                and not info.st_mode&0o077 and info.st_size<=MAX_BYTES,
                'owner checkpoint must be a private regular file')
        raw=self.path.read_bytes()
        try:
            e=json.loads(raw,object_pairs_hook=_unique);p=e['payload']
            require(set(e)=={'payload','sha256'} and e['sha256']==digest(stable(p))
                    and set(p)==({'schema','store','flashes'}|set(self.identity)|({'bag'} if self.shared_bag else set()))
                    and p['schema']==self._schema() and all(p[k]==v for k,v in self.identity.items()),
                    'checkpoint schema, checksum or registry mismatch')
            require(set(p['flashes'])==set(self.carts) and all(type(x)==str and
                    len(x)==2*FLASH for x in p['flashes'].values()),'native mirror geometry')
            flashes={w:bytes.fromhex(f) for w,f in p['flashes'].items()}
            require(all(len(f)==FLASH for f in flashes.values()),'native mirror size')
            s=decode(stable(p['store']),self.bindings)
            self._validate(s,flashes)
            bag=None
            if self.shared_bag:
                b=p['bag'];require(type(b)==dict and set(b)=={'shared','buckets','active','generation'},'invalid regional bag document')
                bag=RegionalLedger(tuple(tuple(x) for x in b['shared']),tuple((w,tuple(tuple(r) for r in rows)) for w,rows in b['buckets']),b['active'],b['generation'])
            self._validate_bag(s,flashes,bag)
        except (KeyError,TypeError,AttributeError,UnicodeError) as exc:
            raise ValueError('invalid multi-world checkpoint') from exc
        return s,flashes,digest(raw),bag

    def _read(self):
        s,f,h,_=self._read_joint();return s,f,h

    def recover_joint(self):
        with self._lock():return self._read_joint()

    def _write_locked(self,s,flashes,bag=None):
        data=self._data(s,flashes,bag)
        fd,tmp=tempfile.mkstemp(prefix='.'+self.path.name+'.',dir=self.path.parent)
        replaced=False
        try:
            with os.fdopen(fd,'wb') as f:
                f.write(data);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path);replaced=True
            try:
                d=os.open(self.path.parent,os.O_RDONLY|os.O_DIRECTORY)
                try:os.fsync(d)
                finally:os.close(d)
            except OSError as exc:raise DurabilityUncertain('owner publication uncertain') from exc
        finally:
            if not replaced:
                try:os.unlink(tmp)
                except FileNotFoundError:pass
        return digest(data)

    def initialize(self,state,flashes,*,bag=None):
        with self._lock():
            require(not self.path.exists() and not self.path.is_symlink(),'owner already exists')
            if self.shared_bag and bag is None:bag=self._seed_bag(state,flashes)
            return self._write_locked(state,flashes,bag)

    def view(self,world):
        require(world in (RR,GG) and world in self.carts,'unknown or dormant world')
        return ActiveView(self,world)

    def _stage(self,s,flashes,dest,page):
        require(dest in (RR,GG) and dest in self.carts and dest!=s.active,'invalid or dormant travel route')
        # Rebase the active world only after all native mirrors have passed
        # the verified checkpoint. Unsupported party members refuse rather
        # than being silently stripped or adapted.
        provisional=make(dest,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        p=self.profiles[dest].native;c=self.carts[dest]
        before=read(p,c.original,flashes[dest])
        stage,commit=(rr.named_stage,rr.named_commit) if dest==RR else (gg.named_stage,gg.commit)
        prepared=stage(provisional,p,page,self.bindings,c.original,before)
        after=read(p,c.original,prepared.staged)
        out=commit(provisional,p,prepared,self.bindings,c.original,before,after)
        require(out.entries==s.entries and out.generation==s.generation+1,'travel changed canonical ownership')
        return out,{**flashes,dest:after.flash},before,after

    def travel(self,dest,page,expected_sha,source_peer,dest_peer,source_aliases,dest_aliases):
        """One frozen peer pair; target RAM/Flash read back before publication.

        Source and destination must match the complete saved mirror pair.
        Session routing may be enabled by the caller only after return.
        Uncertain durability/rollback raises FatalTravel; do not resume.
        """
        require(not self.shared_bag,'shared bag travel requires a unified native route adapter')
        with self._lock():
            s,flashes,sha=self._read()
            require(sha==expected_sha,'stale canonical checkpoint')
            out,new,before,after=self._stage(s,flashes,dest,page)
            src=self.carts[s.active];srcp=self.profiles[s.active].native
            srcsnap=read(srcp,src.original,flashes[s.active])
            source_ram=source_peer.read_ram();target_ram=dest_peer.read_ram()
            require(source_peer.read_flash()==flashes[s.active] and dest_peer.read_flash()==before.flash,
                    'unreconciled active or changed dormant native Flash')
            plan(srcsnap,srcsnap,source_aliases,source_ram)
            delta=plan(before,after,dest_aliases,target_ram);want=apply_bytes(delta,target_ram)
            def source_exact():
                return source_peer.read_flash()==flashes[s.active] and source_peer.read_ram()==source_ram
            require(source_exact() and dest_peer.read_flash()==before.flash and dest_peer.read_ram()==target_ram,
                    'native peer changed during preflight')
            try:
                require(dest_peer.write_flash(after.flash) is not False,'native target Flash refused')
                require(dest_peer.write_changes(delta.changes) is not False,'native target RAM refused')
                require(source_exact() and dest_peer.read_flash()==after.flash and dest_peer.read_ram()==want,
                        'paired complete readback mismatch')
                result=self._write_locked(out,new)
            except DurabilityUncertain as exc:
                raise FatalTravel('publication uncertain; recover both mirrors') from exc
            except Exception:
                try:
                    from xgba_shared_pc_live import Change
                    now=dest_peer.read_ram()
                    reverse=[]
                    for x in delta.changes:
                        at=x.address-0x02000000
                        require(now[at] in (x.before,x.after),'unexplained rollback byte')
                        if now[at]==x.after:reverse.append(Change(x.address,x.after,x.before))
                    require(dest_peer.write_changes(tuple(reverse)) is not False,'rollback RAM refused')
                    require(dest_peer.write_flash(before.flash) is not False,'rollback Flash refused')
                    require(source_exact() and dest_peer.read_flash()==before.flash and dest_peer.read_ram()==target_ram,
                            'paired rollback readback mismatch')
                except Exception as exc:raise FatalTravel('rollback unsafe; stop both peers') from exc
                raise
            return out,result

    def _joint_candidate(self,s,flashes,bag,dest,page,original_source,original_target,*,portal=False,portal_previous=0):
        from xgba_resident_pc_frozen_plan import FrozenSnapshot, RAM, IWRAM, LCD
        out,new,before,after=self._stage(s,flashes,dest,page)
        src=s.active;sc,dc=self.carts[src],self.carts[dest]
        sf=FrozenSnapshot(original_source,sc.selector);df=FrozenSnapshot(original_target,dc.selector)
        require(sf.flash()==flashes[src] and df.flash()==before.flash,'unreconciled or changed native mirrors')
        if portal:
            from xgba_resident_pc_portal import portal_aliases,PROFILES
            sa=portal_aliases(self,src,sf,boarded=True,selected=PROFILES[dest][0]);da=portal_aliases(self,dest,df,boarded=True,selected=portal_previous)
        else:
            sa=self.profiles[src].gate(sf,sc.selector);da=self.profiles[dest].gate(df,dc.selector)
        if not portal:require(sf.ram(0x020370b8,4)==df.ram(0x020370b8,4)==bytes(4),'selector token overlaps joint travel')
        self.verify_bag_snapshot(src,original_source,portal=portal)
        _,dw=self._bag_witness(dest,original_target)
        plan(read(self.profiles[src].native,sc.original,sf.flash()),read(self.profiles[src].native,sc.original,sf.flash()),sa,sf.ram(0x02000000,RAM))
        src_adapter,dst_adapter=region(src),region(dest)
        bag_next=src_adapter.stage_depart(sc.original,sf.flash(),bag,s.generation,dst_adapter.PROFILE)
        bag_only,bp=bag_plan(dest,dc.original,before.flash,bag_next,dw,expected_sha=digest(before.flash),
                           expected_save_generation=before.generation,allow_pc_selector=True,portal=portal,allow_selector_portal=portal,compact_shared=True)
        final=dst_adapter.rewrite(dc.original,after.flash,bag_next,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        require(dst_adapter.capture(dc.original,final)==dst_adapter.capture(dc.original,bag_only),'joint bag projection differs')
        final_pc=read(self.profiles[dest].native,dc.original,final)
        require((final_pc.storage,final_pc.party,final_pc.generation)==(after.storage,after.party,after.generation),'bag changed PC or party')
        delta=compose(plan(before,after,da,df.ram(0x02000000,RAM)),tuple(Change(*c) for c in bp.changes))
        merged=apply_bytes(delta,df.ram(0x02000000,RAM))
        projected=merged+original_target[RAM:RAM+IWRAM]+final+original_target[-LCD:]
        self.verify_bag_snapshot(dest,projected,portal=portal)
        out=make(dest,out.generation,out.boxes,out.entries,self.bindings,
                 tuple(replace(c,flash_sha=digest(final)) if c.world==dest else c for c in out.caches))
        new={**flashes,dest:final}
        # Prepublication full validation includes dormant local custody.
        self._validate(out,new);self._validate_bag(out,new,bag_next)
        return out,new,bag_next,before,final,delta,projected

    def travel_joint(self,dest,page,expected_sha,source_peer,dest_peer,*,projection_guard=None):
        """Private paired PC-field handoff with one PC/bag publication.

        Both peers supply complete paused native snapshots and exact
        compare/write access. This is a reviewed PC-context diagnostic
        handoff, NOT a guest-triggered TARDIS route or open-world gate.
        The actual C portal adapter must bind its own event/context.
        An optional independent native byte/alias validator can refuse the
        fully computed destination image before either peer is changed.
        """
        from xgba_resident_pc_frozen_plan import FrozenSnapshot, RAM, IWRAM, LCD
        require(self.shared_bag,'regional owner required for joint travel')
        with self._lock():
            s,flashes,sha,bag=self._read_joint()
            require(sha==expected_sha,'stale canonical checkpoint')
            original_source=source_peer.read_snapshot();original_target=dest_peer.read_snapshot()
            out,new,bag_next,before,final,delta,projected=self._joint_candidate(s,flashes,bag,dest,page,original_source,original_target)
            if projection_guard is not None:
                require(projection_guard(dest,original_target,projected) is True,
                        'native joint destination projection refused')
            def exact(a,b):return source_peer.read_snapshot()==a and dest_peer.read_snapshot()==b
            require(exact(original_source,original_target),'native peer changed during preflight')
            try:
                require(dest_peer.write_flash(final) is not False,'native target Flash refused')
                require(dest_peer.write_changes(delta.changes) is not False,'native target RAM refused')
                require(exact(original_source,projected),'joint complete readback mismatch')
                receipt=self._write_locked(out,new,bag_next)
            except DurabilityUncertain as exc:
                raise FatalTravel('joint publication uncertain; recover both mirrors') from exc
            except Exception:
                try:
                    now=dest_peer.read_snapshot();reverse=[]
                    for c in delta.changes:
                        at=c.address-0x02000000
                        require(now[at] in (c.before,c.after),'unexplained joint rollback byte')
                        if now[at]==c.after:reverse.append(Change(c.address,c.after,c.before))
                    require(dest_peer.write_changes(tuple(reverse)) is not False,'joint rollback RAM refused')
                    require(dest_peer.write_flash(before.flash) is not False,'joint rollback Flash refused')
                    require(exact(original_source,original_target),'joint paired rollback readback mismatch')
                except Exception as exc:raise FatalTravel('joint rollback unsafe; stop both peers') from exc
                raise
            return out,bag_next,receipt

    def travel_portal(self,expected_sha,event,adapter,*,previous_departure=None):
        """Single owner publication on a guest-requested frozen native pair.
        The trusted adapter is the same-thread C ABI, never a guest request
        payload or direct unrestricted memory accessor. Destination page is
        its existing logical cache, not a foreign user-controlled index.
        """
        from xgba_resident_pc_portal import route_worlds,dormant_selection
        require(self.shared_bag,'regional owner required for portal travel')
        src,dest=route_worlds(event)
        with self._lock():
            s,flashes,sha,bag=self._read_joint()
            require(sha==expected_sha and s.active==src,'stale portal canonical owner')
            previous=dormant_selection(self,previous_departure,event,s,flashes,sha)
            source,before=adapter.capture(event)
            out,new,bag_next,_,_,_,after=self._joint_candidate(s,flashes,bag,dest,s.cache(dest).page,source,before,portal=True,portal_previous=previous)
            sid=adapter.stage(event,source,before,after)
            try:
                receipt=self._write_locked(out,new,bag_next)
            except DurabilityUncertain as exc:
                raise FatalTravel('portal publication uncertain; both native cores remain frozen') from exc
            except Exception:
                try:adapter.resolve(event,sid,source,before,after,False)
                except Exception as exc:raise FatalTravel('portal rollback refused; stop both peers') from exc
                raise
            try:adapter.resolve(event,sid,source,before,after,True)
            except Exception as exc:raise FatalTravel('portal acknowledgement refused after publication; recover both mirrors') from exc
            return out,bag_next,receipt

class FatalTravel(RuntimeError):pass

class ActiveView:
    """Duck-compatible Checkpoint for the existing ResidentPC selector host."""
    def __init__(self,owner,world):
        self.owner=owner;self.bindings=owner.bindings
        self.profile=owner.profiles[world];c=owner.carts[world]
        self.original=c.original;self.cart=c.selector
    def recover(self):
        s,f,h=self.owner.recover()
        require(s.active==self.profile.world,'inactive mirror cannot own PC')
        return s,f[s.active],h
    def publish(self,s,flash,*,expected_sha,bag_snapshot=None):
        o=self.owner;w=self.profile.world;p=self.profile.native
        with o._lock():
            old,flashes,h,bag=o._read_joint()
            require(h==expected_sha and old.active==s.active==w and s.generation==old.generation+1,
                    'stale or inactive PC publication')
            prior=read(p,self.original,flashes[w]);after=read(p,self.original,flash)
            if after.generation==prior.generation:
                stage,commit=(rr.named_stage,rr.named_commit) if w==RR else (gg.named_stage,gg.commit)
                prep=stage(old,p,s.cache(w).page,self.bindings,self.original,prior)
                expected=commit(old,p,prep,self.bindings,self.original,prior,after)
            else:expected=reconcile_native(old,p,self.bindings,self.original,after,old.generation)
            require(s==expected,'not a reviewed page or ordinary native Save')
            if o.shared_bag:
                require(type(bag_snapshot)==bytes and bag_snapshot[0x48000:0x68000]==flash,'shared bag requires exact live Flash witness')
                o.verify_bag_snapshot(w,bag_snapshot)
                adapter=region(w)
                if prior.generation==after.generation:
                    require(adapter.capture(self.original,flash)==adapter.capture(self.original,flashes[w]),'PC page altered native bag')
                    bag=replace(bag,generation=s.generation)
                else:
                    bag=bag_reconcile(bag,adapter.PROFILE,adapter.native(self.original,flash)[2],old.generation)
            return o._write_locked(s,{**flashes,w:flash},bag)
