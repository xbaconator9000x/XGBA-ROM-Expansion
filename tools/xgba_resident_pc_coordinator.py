"""Resident host service for reviewed R105/R106 native shared PC selectors.

One service per paused active core. The host invokes poll() after each
native frame with released input, and presents Status to its player. No
developer-supplied logical page number, guest pointer, or arbitrary profile.
This module does not wire the separate C TARDIS travel coordinator.
"""
from dataclasses import dataclass
from pathlib import Path
from contextlib import contextmanager
import fcntl
import json
import os
import stat
import tempfile

import xgba_rr_shared_pc_numeric_request as rr
import xgba_ghost_shared_pc_request as gg
from xgba_shared_pc_rr_ghost import RR, GG, profiles
from xgba_shared_pc_ledger import FLASH, read, observe, digest, require
from xgba_shared_pc_live import plan
from xgba_paged_pc import (encode, decode, stable, _unique, project, reconcile_native,
                           DurabilityUncertain)
from xgba_paged_pc_live_rr import RAM_BASE, RAM_BYTES, FIELD_CB, FIELD_COORDS, FIELD_LCD, FatalPageCommit
from xgba_rr_shared_pc_named import NAME_OFFSET, NAME_BYTES, box_name
from xgba_rr_shared_pc_numeric import TOKEN_RAM

SCHEMA = 'xgba-resident-pc-checkpoint-v1'
MAX_CHECKPOINT = 34 * 1024 * 1024
CANCEL_SETTLE_FRAMES = 4
MAX_PENDING_FRAMES = 3600  # 60s of polled native frames; never reuse an old arm


@dataclass(frozen=True)
class Profile:
    world: str
    cart_sha: str
    field: str
    panel: str
    crop: tuple
    coordinates: bytes
    native: object
    gate: object
    receiver: object


def reviewed(world,cart_sha=None):
    if world == RR:
        return Profile(RR, rr.NUM_CART, FIELD_LCD,
                       rr.PANEL, rr.PANEL_CROP, FIELD_COORDS,
                       profiles()[RR], rr.gate, rr.Receiver)
    if world == GG and cart_sha==gg.ORIGIN_CART:
        return Profile(GG,gg.ORIGIN_CART,gg.ORIGIN_LCD,gg.ORIGIN_PANEL,gg.CROP,gg.COORDS,
                       gg.PROFILE,gg.origin_gate,gg.OriginReceiver)
    if world == GG:
        return Profile(GG, gg.CART, gg.LCD, gg.PANEL, gg.CROP, gg.COORDS,
                       gg.PROFILE, gg.gate, gg.Receiver)
    raise ValueError('shared PC selector not reviewed for active world')


def binding_pin(bindings):
    """Pin the complete trusted identity/encoding registry, not just species IDs."""
    rows = []
    for b in sorted(bindings, key=lambda b:b.identity):
        rows.append([b.identity, b.origin, b.species, list(b.progression), [
            [r.number, digest(r.canonical), [
                [v.world, [digest(c) for c in v.parties],
                 None if v.boxed is None else digest(v.boxed)]
                for v in r.views]]
            for r in b.revisions]])
    return digest(stable(rows))


def check_snapshot(store, bindings, profile, original, cart, flash):
    """Validate the active logical cache, independent owner records and exact native view."""
    require(store.active == profile.world and digest(cart) == profile.cart_sha,
            'active world/cartridge is not the reviewed selector')
    if profile.cart_sha==gg.ORIGIN_CART:
        require(all(c.world==GG for c in store.caches), "plain Ghost selector is native-origin only")
    cache = store.cache(profile.world)
    require(cache is not None and cache.capacity == profile.native.slots and
            cache.epoch == store.generation and digest(flash) == cache.flash_sha,
            'active checkpoint not current or native save not paired')
    snap = read(profile.native, original, flash)
    require(snap.generation == cache.native_generation and
            snap.storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES] == box_name(cache.page),
            'native saved generation/box title differs')
    window = project(store, profile.native, cache.page, bindings)
    require(window.native == cache.observed and
            observe(snap, bindings, cache.observed) == cache.observed,
            'native owner/cache mismatch')
    return snap


class Checkpoint:
    """One atomic private file contains canonical store AND active native Flash.

    The ordinary native save remains live in the core; this sidecar is the
    crash-recoverable paired checkpoint. It is never an external export. All
    callers use the same CAS lock; ambiguous durability requires remounting
    both halves from one recovered checkpoint.
    """
    def __init__(self, path, bindings, world, original, cart):
        self.path = Path(path)
        self.bindings = tuple(bindings)
        require(type(original) == type(cart) == bytes, "exact reviewed selector bytes required")
        self.profile = reviewed(world,digest(cart))
        self.original = original
        self.cart = cart
        require(type(original) == type(cart) == bytes and digest(cart) == self.profile.cart_sha,
                'exact reviewed selector bytes required')
        if self.profile.cart_sha==gg.ORIGIN_CART:
            require(all(b.origin==GG and all(tuple(v.world for v in r.views)==(GG,)
                        for r in b.revisions) for b in self.bindings),
                    "plain Ghost selector requires native-origin-only bindings")
        self.identity = dict(world=world, original_sha=digest(original),
                             cartridge_sha=self.profile.cart_sha,
                             binding_sha=binding_pin(self.bindings))

    def _data(self, store, flash):
        check_snapshot(store, self.bindings, self.profile, self.original, self.cart, flash)
        payload = dict(schema=SCHEMA, **self.identity, store=json.loads(encode(store, self.bindings)),
                       flash=flash.hex())
        return stable(dict(payload=payload, sha256=digest(stable(payload)))) + b'\n'

    def _read(self):
        info = self.path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and
                not info.st_mode & 0o077 and info.st_size <= MAX_CHECKPOINT,
                'checkpoint is not an owner-private regular file')
        raw = self.path.read_bytes()
        try:
            envelope = json.loads(raw, object_pairs_hook=_unique)
            p = envelope['payload']
            require(type(envelope) == dict and set(envelope) == {'payload','sha256'} and
                    type(p) == dict and envelope['sha256'] == digest(stable(p)),
                    'paired checkpoint checksum mismatch')
            require(set(p) == {'schema','world','original_sha','cartridge_sha','binding_sha','store','flash'} and
                    p['schema'] == SCHEMA and all(p[k] == v for k,v in self.identity.items()),
                    'paired checkpoint identity/profile mismatch')
            require(type(p['flash']) == str and len(p['flash']) == 2*FLASH, 'native Flash size')
            flash = bytes.fromhex(p['flash'])
        except (KeyError, TypeError, ValueError, UnicodeError) as exc:
            raise ValueError('invalid paired checkpoint') from exc
        store = decode(stable(p['store']), self.bindings)
        check_snapshot(store, self.bindings, self.profile, self.original, self.cart, flash)
        return store, flash, digest(raw)

    @contextmanager
    def _lock(self):
        lock = self.path.with_name(self.path.name + '.lock')
        fd = os.open(lock, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'r+b') as f:
            info = os.fstat(f.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and
                    not info.st_mode & 0o077, 'unsafe paired checkpoint lock')
            fcntl.flock(f, fcntl.LOCK_EX)
            yield

    def recover(self):
        """Cold host uses both store and Flash from this one verified file."""
        with self._lock():
            return self._read()

    def publish(self, store, flash, *, expected_sha):
        data = self._data(store, flash)
        require(len(data) <= MAX_CHECKPOINT, 'paired checkpoint too large')
        with self._lock():
            if self.path.exists() or self.path.is_symlink():
                old, old_flash, old_sha = self._read()
                require(expected_sha == old_sha and store.generation == old.generation+1,
                        'stale paired checkpoint publication')
                require(store.boxes == old.boxes and
                        tuple(c for c in store.caches if c.world != store.active) ==
                        tuple(c for c in old.caches if c.world != old.active),
                        'unrelated native world or capacity changed')
                prior = read(self.profile.native,self.original,old_flash)
                after = read(self.profile.native,self.original,flash)
                if after.generation == prior.generation:
                    # Recreate the only allowed host page transaction; this
                    # also forbids arbitrary hidden logical-owner edits.
                    stage = rr.named_stage if self.profile.world == RR else gg.named_stage
                    commit = rr.named_commit if self.profile.world == RR else gg.commit
                    prepared = stage(old,self.profile.native,store.cache(store.active).page,
                                     self.bindings,self.original,prior)
                    expected = commit(old,self.profile.native,prepared,self.bindings,
                                      self.original,prior,after)
                else:
                    expected = reconcile_native(old,self.profile.native,self.bindings,
                                                self.original,after,old.generation)
                require(store == expected,'paired publication is not a reviewed page or native Save')
                previous = {e.identity:e for e in old.entries}
                current = {e.identity:e for e in store.entries}
                reg = {b.identity:b for b in self.bindings}
                require(set(previous) == set(current), 'implicit acquisition/release')
                for key,e in previous.items():
                    n = current[key]
                    require((e.origin,e.species) == (n.origin,n.species), 'owner provenance changed')
                    if key in reg:
                        require(reg[key].rank(n.revision) >= reg[key].rank(e.revision),
                                'native revision rollback')
                    else:
                        require(e == n, 'opaque owner changed')
            else:
                require(expected_sha is None, 'missing paired checkpoint')
            fd, tmp = tempfile.mkstemp(prefix='.' + self.path.name + '.', dir=self.path.parent)
            replaced = False
            try:
                with os.fdopen(fd, 'wb') as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, self.path)
                replaced = True
                try:
                    d = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
                    try:
                        os.fsync(d)
                    finally:
                        os.close(d)
                except OSError as exc:
                    raise DurabilityUncertain('paired checkpoint replaced; durability uncertain') from exc
            finally:
                if not replaced:
                    try:
                        os.unlink(tmp)
                    except FileNotFoundError:
                        pass
        return digest(data)


@dataclass(frozen=True)
class Status:
    kind: str
    message: str = ''
    box: int | None = None  # player-facing 1-based number


class ResidentPC:
    """Automatically observe a native chooser, then accept its one-shot request.

    poll() is a paused-core boundary, not a thread or timer. The resident
    host must call it for every frame after releasing input, serialize native
    gameplay with this service, and display messages for refused/faulted
    results. Unsupported menus never cause an inferred address or write.
    """
    def __init__(self, checkpoint, session):
        self.checkpoint = checkpoint
        self.profile = checkpoint.profile
        self.session = session
        self.store, flash, self.sha = checkpoint.recover()
        require(session.buf.raw[:len(checkpoint.cart)] == checkpoint.cart and session.flash() == flash,
                'mounted core is not the recovered exact paired checkpoint')
        self.receiver = None
        self.frames = 0
        self.closed_zero = 0
        self.must_close = False
        self.fault = None

    def _publish(self, store):
        self.sha = self.checkpoint.publish(store, self.session.flash(), expected_sha=self.sha)

    def _field(self):
        # Only call the expensive/full gate after known idle callback, exact
        # map coordinates and current LCD; the gate rechecks ROM/aliases.
        s = self.session
        if s.key_id or s.ram(0x030030f0,8) != FIELD_CB:
            return False
        address = int.from_bytes(s.ram(0x03005008,4), 'little')
        if not RAM_BASE <= address <= RAM_BASE+RAM_BYTES-6:
            return False
        return s.ram(address,6) == self.profile.coordinates

    def _stop(self, message):
        self.receiver = None
        self.fault = message
        return Status('faulted',message)

    def _refuse(self, message):
        self.receiver = None
        return Status('refused',message)

    def _durable_current(self):
        state, _, sha = self.checkpoint.recover()
        require(state == self.store and sha == self.sha, 'canonical checkpoint changed elsewhere')

    def _save(self, aliases):
        """Only an ordinary, settled native Save can reconcile local PC edits."""
        s = self.session
        raw = s.flash()
        if digest(raw) == self.store.cache(self.profile.world).flash_sha:
            return Status('idle')
        snap = read(self.profile.native, self.checkpoint.original, raw)
        ram = s.ram(RAM_BASE,RAM_BYTES)
        plan(snap, snap, aliases, ram) # complete saved party/PC alias readback
        candidate = reconcile_native(self.store, self.profile.native, self.checkpoint.bindings,
                                     self.checkpoint.original, snap, self.store.generation)
        require(self.profile.gate(s, self.checkpoint.cart) == aliases and
                s.flash() == raw and s.ram(RAM_BASE,RAM_BYTES) == ram,
                'native ordinary Save changed during reconciliation')
        self._publish(candidate)
        self.store = candidate
        return Status('checkpoint','Shared PC saved.',candidate.cache(self.profile.world).page+1)

    def poll(self):
        if self.fault:
            return Status('faulted',self.fault)
        s = self.session
        p = self.profile
        if self.receiver is not None:
            self.frames += 1
            if self.frames > MAX_PENDING_FRAMES:
                self.must_close = True
                return self._refuse('Shared box request expired. Open the PC again.')
        if not self._field():
            self.closed_zero = 0
            return Status('waiting' if self.receiver else 'idle')
        if s.lcd_hash() == p.field:
            self.must_close = False
            if self.receiver is None and digest(s.flash()) == self.store.cache(p.world).flash_sha:
                return Status('idle')
            if self.receiver is not None:
                token = s.ram(TOKEN_RAM,4)
                # Native decimal menus temporarily close while accumulating digits.
                # Commit magic is written only after final Yes; partial tokens
                # are not malformed requests and must not consume the arm.
                if token[2:]==bytes(2):
                    if token[:2]!=bytes(2):
                        self.closed_zero = 0
                        return Status("waiting")
                    self.closed_zero += 1
                    if self.closed_zero < CANCEL_SETTLE_FRAMES:
                        return Status("waiting")
            try:
                aliases = p.gate(s,self.checkpoint.cart)
                if self.receiver is None:
                    # Do not consume a token left by a previous/forged request.
                    # Ordinary Save reconciliation remains independent of it.
                    return self._save(aliases)
                receiver, self.receiver = self.receiver, None
                self._durable_current()
                candidate, receipt = receiver.consume(self.store,self.checkpoint.bindings,
                    self.checkpoint.original,self.checkpoint.cart,s,self._publish)
                self.store = candidate
                if receipt is None:
                    return Status('cancelled','Shared box selection cancelled.')
                return Status('committed','Shared box ready.',receipt['page']+1)
            except (DurabilityUncertain,FatalPageCommit):
                return self._stop('Shared PC checkpoint uncertain. Stop and reload the paired checkpoint.')
            except (ValueError,OSError) as error:
                # A CAS conflict means this mounted core is no longer the
                # durable owner even if its transient writes rolled back.
                try:
                    self._durable_current()
                except (ValueError,OSError):
                    return self._stop('Shared PC changed elsewhere. Stop and reload the paired checkpoint.')
                if isinstance(error,ValueError) and 'outside canonical capacity' in str(error):
                    return self._refuse(f'Choose a box from 1 to {self.store.boxes}.')
                return self._refuse('Shared PC request refused. Save normally, then reopen the PC.')
        self.closed_zero = 0
        if self.receiver is None and not self.must_close and s.ram(TOKEN_RAM,4) == bytes(4) and digest(s.image().crop(p.crop).tobytes()) == p.panel:
            try:
                self._durable_current()
                receiver = p.receiver()
                receiver.arm(self.store,self.checkpoint.bindings,self.checkpoint.cart,s)
                self.receiver = receiver
                self.frames = 0
                self.closed_zero = 0
                return Status('armed')
            except (ValueError,OSError):
                try:
                    self._durable_current()
                except (ValueError,OSError):
                    return self._stop('Shared PC changed elsewhere. Stop and reload the paired checkpoint.')
                return self._refuse('Shared PC unavailable. Save normally, then reopen the PC.')
        return Status('waiting' if self.receiver else 'idle')

    def advance(self, frame, frames=1):
        """Resident host entry point. frame() runs exactly one native frame.

        The callback must release input before returning; no concurrent core
        activity may occur while poll() executes. The service halts further
        frames on uncertainty, so the caller can recover both durable halves.
        Only meaningful statuses are returned to the host player interface.
        """
        require(type(frames) == int and 0 <= frames <= 3600,'invalid native frame batch')
        if self.fault:
            return (Status('faulted',self.fault),)
        results = []
        for _ in range(frames):
            frame()
            state = self.poll()
            if state.kind not in ('idle','waiting'):
                results.append(state)
            if self.fault:
                break
        return tuple(results)
