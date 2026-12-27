"""R113 single durable owner for paged PC and narrowly scoped travel.

All registered native Flash mirrors participate in one CAS checkpoint.
An inactive mirror is never an authoritative owner. No legacy TARDIS
state.json is read or written. This is the owner/transaction layer, not
a C/JNI routing adapter; the caller must have frozen both native cores.
"""
from dataclasses import dataclass
from pathlib import Path
import json, os, stat, tempfile
from xgba_resident_pc_coordinator import Checkpoint, binding_pin, check_snapshot, reviewed, gg, rr, RR, GG
from xgba_paged_pc import make, encode, decode, stable, _unique, project, reconcile_native, DurabilityUncertain
from xgba_shared_pc_ledger import read, observe, digest, require, FLASH
from xgba_rr_shared_pc_named import NAME_OFFSET, NAME_BYTES, box_name
from xgba_shared_pc_live import plan, apply_bytes

SCHEMA='xgba-resident-multi-owner-v1'
MAX_BYTES=36*1024*1024

@dataclass(frozen=True)
class Cart:
    world:str
    original:bytes
    selector:bytes

class MultiOwner(Checkpoint):
    """Use through world-specific handles, never parallel single-world files."""
    def __init__(self,path,bindings,carts):
        self.path=Path(path)
        self.bindings=tuple(bindings)
        self.carts={c.world:c for c in carts}
        require(len(self.carts)==len(carts) and set(self.carts)=={RR,GG},
                'exact reviewed two-world registry required')
        self.profiles={}
        for w,c in self.carts.items():
            require(type(c)==Cart and type(c.original)==type(c.selector)==bytes,'exact cartridge bytes required')
            p=reviewed(w,digest(c.selector))
            require(p.cart_sha==digest(c.selector) and p.cart_sha!=gg.ORIGIN_CART,
                    'origin-only or unknown selector cannot participate in multi-world ownership')
            self.profiles[w]=p
        self.identity=dict(binding_sha=binding_pin(self.bindings),
                           carts={w:[digest(c.original),digest(c.selector)] for w,c in self.carts.items()})

    def _validate(self,s,flashes):
        require(set(flashes)==set(self.carts)=={c.world for c in s.caches},
                'all native mirrors must be paired')
        for w,p in self.profiles.items():
            c=self.carts[w];raw=flashes[w];cached=s.cache(w)
            require(type(raw)==bytes and len(raw)==FLASH and cached.capacity==p.native.slots
                    and cached.flash_sha==digest(raw),'native mirror checksum/capacity drift')
            snap=read(p.native,c.original,raw)
            require(snap.generation==cached.native_generation
                    and snap.storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES]==box_name(cached.page)
                    and observe(snap,self.bindings,cached.observed)==cached.observed,
                    'native mirror identity or page drift')
        w=s.active; c=self.carts[w]
        check_snapshot(s,self.bindings,self.profiles[w],c.original,c.selector,flashes[w])

    def _data(self,s,flashes):
        self._validate(s,flashes)
        p=dict(schema=SCHEMA,**self.identity,store=json.loads(encode(s,self.bindings)),
               flashes={w:f.hex() for w,f in flashes.items()})
        raw=stable(dict(payload=p,sha256=digest(stable(p))))+b'\n'
        require(len(raw)<=MAX_BYTES,'multi-world checkpoint exceeds size limit')
        return raw

    def _read(self):
        info=self.path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid()
                and not info.st_mode&0o077 and info.st_size<=MAX_BYTES,
                'owner checkpoint must be a private regular file')
        raw=self.path.read_bytes()
        try:
            e=json.loads(raw,object_pairs_hook=_unique);p=e['payload']
            require(set(e)=={'payload','sha256'} and e['sha256']==digest(stable(p))
                    and set(p)=={'schema','binding_sha','carts','store','flashes'}
                    and p['schema']==SCHEMA and all(p[k]==v for k,v in self.identity.items()),
                    'checkpoint schema, checksum or registry mismatch')
            require(set(p['flashes'])==set(self.carts) and all(type(x)==str and
                    len(x)==2*FLASH for x in p['flashes'].values()),'native mirror geometry')
            flashes={w:bytes.fromhex(f) for w,f in p['flashes'].items()}
            require(all(len(f)==FLASH for f in flashes.values()),'native mirror size')
            s=decode(stable(p['store']),self.bindings)
            self._validate(s,flashes)
        except (KeyError,TypeError,AttributeError,UnicodeError) as exc:
            raise ValueError('invalid multi-world checkpoint') from exc
        return s,flashes,digest(raw)

    def _write_locked(self,s,flashes):
        data=self._data(s,flashes)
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

    def initialize(self,state,flashes):
        with self._lock():
            require(not self.path.exists() and not self.path.is_symlink(),'owner already exists')
            return self._write_locked(state,flashes)

    def view(self,world):
        require(world in self.carts,'unknown world')
        return ActiveView(self,world)

    def _stage(self,s,flashes,dest,page):
        require(dest in self.carts and dest!=s.active,'invalid travel route')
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
    def publish(self,s,flash,*,expected_sha):
        o=self.owner;w=self.profile.world;p=self.profile.native
        with o._lock():
            old,flashes,h=o._read()
            require(h==expected_sha and old.active==s.active==w and s.generation==old.generation+1,
                    'stale or inactive PC publication')
            prior=read(p,self.original,flashes[w]);after=read(p,self.original,flash)
            if after.generation==prior.generation:
                stage,commit=(rr.named_stage,rr.named_commit) if w==RR else (gg.named_stage,gg.commit)
                prep=stage(old,p,s.cache(w).page,self.bindings,self.original,prior)
                expected=commit(old,p,prep,self.bindings,self.original,prior,after)
            else:expected=reconcile_native(old,p,self.bindings,self.original,after,old.generation)
            require(s==expected,'not a reviewed page or ordinary native Save')
            return o._write_locked(s,{**flashes,w:flash})
