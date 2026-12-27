"""Controller integration using fictional complete native-shaped Flash/RAM.

Real reviewed profile selector/transaction logic is exercised; exact donor
hashes and LCD captures are replaced only in this test. No ROM gameplay,
native emulator output or actual player ownership is claimed.
"""
import ctypes as C
import struct
import tempfile
import unittest
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from xgba_resident_pc_coordinator import *
from xgba_shared_pc_ledger import Binding, Revision, View, Profile as NativeProfile, checksum, put16
from xgba_shared_pc_rr_ghost import RR_LAYOUT, FR_LAYOUT
from xgba_shared_pc_live import Aliases, _slices
from xgba_paged_pc import Cache, Entry, Logical, make, entry, stage_native, commit_page
from xgba_rr_shared_pc_named import DEFAULT_NAME, NEIGHBOUR_PREFIX, NEIGHBOUR_SUFFIX
from xgba_rr_shared_pc_numeric import TOKEN_BASE, NUM_MAGIC, NEXT, PREVIOUS
from test_xgba_shared_pc_ledger import fixture

CART=b'fictional selector bytes'
ORIGIN=b'fictional original donor bytes'
PANEL=b'fictional reviewed menu pixels'
RAM_BASE=0x02000000
SB=0x0202552c
PC=0x02029314

def raw_card(uid8,tag,n=100):return uid8+bytes([tag])*(n-8)

def bindings():
    out=[]
    for i,key in enumerate((b'OWNED001',b'OWNED002')):
        a=raw_card(key,3+i)
        b=raw_card(key,13+i)
        out.append(Binding(key.hex(),RR,'fictional-'+str(i),(Revision(0,a,(
            View(RR,(a,),raw_card(key,23+i,58)),View(GG,(b,),raw_card(key,33+i,80)))),)))
    return tuple(out)

def name_flash(profile, raw, page):
    raw=bytearray(raw)
    remaining=NAME_OFFSET-NAME_BYTES
    for sid in range(5,14):
        n=profile.layout[sid][1]
        if 0<=remaining and remaining+3*NAME_BYTES<=n:
            at=sid*4096
            label=(NEIGHBOUR_PREFIX if profile.world==RR else bytes(9))+box_name(page)+NEIGHBOUR_SUFFIX
            raw[at+remaining:at+remaining+len(label)]=label
            put16(raw,at+0xff6,checksum(raw[at:at+n]))
            # A fictional local story marker outside PC sectors.
            raw[10]=73
            put16(raw,0xff6,checksum(raw[:profile.layout[0][1]]))
            return bytes(raw)
        remaining-=n
    raise AssertionError('fictional native name location')

class FakeCore:
    def __init__(self, profile, flash, field):
        self.profile=profile
        self.buf=SimpleNamespace(raw=CART)
        self.key_id=0
        self.callbacks=FIELD_CB
        self.coords=FIELD_COORDS if profile.world==RR else gg.COORDS
        self.C=C
        self._ram=C.create_string_buffer(RAM_BYTES)
        self._flash=C.create_string_buffer(FLASH)
        self.memory={RAM_BASE:(C.addressof(self._ram),RAM_BYTES)}
        self.lib=SimpleNamespace(retro_get_memory_data=lambda _:C.addressof(self._flash),
                                 retro_get_memory_size=lambda _:FLASH)
        self.field=field;self.screen='field'
        self.load_flash(flash)
    def load_flash(self,raw):
        C.memmove(C.addressof(self._flash),raw,FLASH)
        snap=read(self.profile,ORIGIN,raw)
        for address,data in _slices(snap,Aliases(SB,PC)):
            self.put(address,data)
    def put(self,address,data):
        C.memmove(C.addressof(self._ram)+address-RAM_BASE,data,len(data))
    def ram(self,address,size):
        if address==0x030030f0:return self.callbacks
        if address==0x03005008:return struct.pack('<I',SB)
        if address==0x03005010:return struct.pack('<I',PC)
        if address==SB and size==6:return self.coords
        return C.string_at(C.addressof(self._ram)+address-RAM_BASE,size)
    def image(self):
        assert self.screen in ('panel','other')
        return SimpleNamespace(crop=lambda _:SimpleNamespace(tobytes=lambda: PANEL if self.screen=='panel' else b'other'))
    def lcd_hash(self):return self.field if self.screen=='field' else 'fictional-other-screen'
    def flash(self):return C.string_at(C.addressof(self._flash),FLASH)
    def panel(self):
        self.screen='panel';self.put(TOKEN_RAM,bytes(4))
    def close_request(self,n,magic=NUM_MAGIC):
        self.screen='field';self.put(TOKEN_RAM,struct.pack('<HH',n,magic))

class Resident(unittest.TestCase):
    def create(self,world,stack,path):
        p=NativeProfile(world,RR_LAYOUT if world==RR else FR_LAYOUT,
                        58 if world==RR else 80,30,33064 if world==RR else 33604,
                        lambda rom,raw:require(rom==ORIGIN,'fixture original refused'))
        if world==RR:
            stack.enter_context(patch('xgba_resident_pc_coordinator.profiles',return_value={RR:p}))
            stack.enter_context(patch('xgba_paged_pc_live_rr.profiles',return_value={RR:p}))
            stack.enter_context(patch.object(rr,'NUM_CART',digest(CART)))
            stack.enter_context(patch.object(rr,'PANEL',digest(PANEL)))
            field=FIELD_LCD
        else:
            stack.enter_context(patch.object(gg,'PROFILE',p))
            stack.enter_context(patch.object(gg,'CART',digest(CART)))
            stack.enter_context(patch.object(gg,'PANEL',digest(PANEL)))
            field=gg.LCD
        bs=bindings()
        cards=[b.revision(0).view(world).parties[0] for b in bs]
        raw=name_flash(p,fixture(p,[cards[0]]),0)
        before=read(p,ORIGIN,raw)
        cache=Cache(world,0,30,before.generation,digest(raw),observe(before,bs),0)
        other=GG if world==RR else RR
        dormant=Cache(other,0,30,1,'a'*64,(),0)
        state=make(world,0,120,(entry(bs[0],0,Logical('party',0)),
                               entry(bs[1],0,Logical('box',3301))),bs,(cache,dormant))
        c=Checkpoint(path,bs,world,ORIGIN,CART);c.publish(state,raw,expected_sha=None)
        core=FakeCore(p,raw,field)
        return p,bs,c,core,ResidentPC(c,core),cards

    def choose(self,host,core,token):
        self.assertEqual(host.advance(core.panel)[0].kind,'armed')
        return host.advance(lambda:core.close_request(token))[0]

    def test_both_worlds_actual_coordinator_transactions(self):
        for world in (RR,GG):
            with self.subTest(world=world), tempfile.TemporaryDirectory() as d, ExitStack() as stack:
                p,bs,c,core,host,cards=self.create(world,stack,Path(d)/'private.json')
                original=host.store
                # No externally provided page; native panel plus one-shot token.
                self.assertEqual(self.choose(host,core,TOKEN_BASE+111),
                                 Status('committed','Shared box ready.',111))
                snap=read(p,ORIGIN,core.flash())
                self.assertEqual(snap.boxed[0][0],1)
                self.assertEqual(snap.storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES],box_name(110))
                self.assertEqual(core.flash()[10],73)
                self.assertEqual(core.ram(PC,33744),snap.storage)
                self.assertEqual(snap.party,(cards[0],))
                self.assertEqual(host.store.entries,original.entries)
                self.assertEqual(host.store.cache(GG if world==RR else RR),original.cache(GG if world==RR else RR))
                state,disk,sha=c.recover()
                self.assertEqual((state,disk,sha),(host.store,core.flash(),host.sha))
                self.assertEqual(host.poll().kind,'idle') # still-present stale token is not reused
                self.assertEqual(self.choose(host,core,NEXT).box,112)
                self.assertEqual(self.choose(host,core,PREVIOUS).box,111)
                # Ordinary fixture Save after native withdrawal, not a capture.
                settled=name_flash(p,fixture(p,cards,gen=2),110)
                core.load_flash(settled);core.screen='field'
                self.assertEqual(host.poll().kind,'checkpoint')
                self.assertEqual(host.store.entries[1].position,Logical('party',1))
                cold_state,cold_flash,cold_sha=c.recover()
                cold=FakeCore(p,cold_flash,core.field)
                again=ResidentPC(c,cold)
                self.assertEqual((again.store,again.sha),(cold_state,cold_sha))
                self.assertEqual(read(p,ORIGIN,cold.flash()).party,tuple(cards))
                self.assertEqual(read(p,ORIGIN,cold.flash()).boxed,())
                self.assertEqual(again.poll().kind,'idle')

    def test_unarmed_invalid_cancel_and_unsaved_no_writes(self):
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            p,bs,c,core,h,_=self.create(RR,stack,Path(d)/'pc.json')
            baseline=(h.store,core.flash(),h.sha)
            core.close_request(TOKEN_BASE+111)
            self.assertEqual(h.poll().kind,'idle')
            self.assertEqual(self.choose(h,core,PREVIOUS).kind,'refused')
            self.assertEqual(self.choose(h,core,TOKEN_BASE).kind,'refused')
            self.assertEqual(self.choose(h,core,TOKEN_BASE+1000).kind,'refused')
            self.assertEqual(h.advance(core.panel)[0].kind,'armed')
            self.assertEqual(h.advance(lambda:core.close_request(0,0),frames=4)[0].kind,'cancelled')
            core.put(Aliases(SB,PC).native_count,b'\x02') # unsaved native party drift
            self.assertEqual(self.choose(h,core,TOKEN_BASE+111).kind,'refused')
            self.assertEqual((h.store,core.flash(),h.sha),baseline)
            self.assertEqual(c.recover(),baseline)

    def test_partial_native_digit_token_does_not_consume_arm(self):
        for world in (RR,GG):
            with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
                _,_,c,core,h,_=self.create(world,stack,Path(d)/'pc.json')
                initial=c.recover()
                self.assertEqual(h.advance(core.panel)[0].kind,'armed')
                self.assertEqual(h.advance(lambda:core.close_request(TOKEN_BASE+100,0),frames=20),())
                self.assertEqual(c.recover(),initial)
                self.assertIsNotNone(h.receiver)
                self.assertEqual(h.advance(lambda:core.close_request(TOKEN_BASE+111))[0].box,111)
                self.assertEqual(c.recover()[0].cache(world).page,110)

    def test_atomic_rollback_and_uncertain_publication_halts_frames(self):
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            p,bs,c,core,h,_=self.create(GG,stack,Path(d)/'pc.json')
            baseline=(h.store,core.flash(),h.sha)
            h.advance(core.panel)
            core.close_request(TOKEN_BASE+111)
            ram=core.ram(RAM_BASE,RAM_BYTES)
            with patch('xgba_resident_pc_coordinator.os.replace',side_effect=OSError('fixture failure')):
                self.assertEqual(h.poll().kind,'refused')
            self.assertEqual(core.ram(RAM_BASE,RAM_BYTES),ram)
            self.assertEqual(c.recover(),baseline)
            self.assertEqual(core.flash(),baseline[1])
            h.advance(core.panel)
            # replace succeeds, directory fsync fails; new native Flash and
            # checkpoint must not be falsely restored to the previous page.
            with patch('xgba_resident_pc_coordinator.os.fsync',side_effect=[None,OSError('uncertain')]):
                results=h.advance(lambda:core.close_request(TOKEN_BASE+111),frames=5)
            self.assertEqual(len(results),1)
            self.assertEqual(results[0].kind,'faulted')
            latest,raw,_=c.recover()
            self.assertEqual(latest.cache(GG).page,110)
            self.assertEqual(raw,core.flash())
            with patch.object(core,'panel',side_effect=AssertionError('faulted host ran frame')):
                self.assertEqual(h.advance(core.panel)[0].kind,'faulted')

    def test_expiry_and_wrong_mounted_or_checkpoint_identity(self):
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            p,bs,c,core,h,_=self.create(RR,stack,Path(d)/'pc.json')
            with patch('xgba_resident_pc_coordinator.MAX_PENDING_FRAMES',2):
                self.assertEqual(h.advance(core.panel)[0].kind,'armed')
                core.screen='other'
                self.assertEqual(h.advance(lambda:None,frames=3)[0].kind,'refused')
                self.assertEqual(h.advance(core.panel),()) # same interaction cannot re-arm
            core.close_request(TOKEN_BASE+111)
            self.assertEqual(h.poll().kind,'idle')
            self.assertEqual(h.store.cache(RR).page,0)
            core.buf.raw=b'wrong'
            with self.assertRaisesRegex(ValueError,'mounted core'):
                ResidentPC(c,core)
            with self.assertRaises(ValueError):Checkpoint(c.path,bs,RR,b'wrong',CART).recover()
            with self.assertRaisesRegex(ValueError,'not reviewed'):Checkpoint(c.path,bs,'unbound',ORIGIN,CART)

    def test_checkpoint_refuses_forged_hidden_owner_and_corruption(self):
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            p,bs,c,core,h,_=self.create(RR,stack,Path(d)/'pc.json')
            old=h.store
            # Give a hidden canonical owner an arbitrary new index while
            # leaving active native page and its visible records unchanged.
            forged=replace(old,generation=1,
                entries=(old.entries[0],replace(old.entries[1],position=Logical('box',3302))),
                caches=tuple(replace(x,epoch=1) if x.world==RR else x for x in old.caches))
            with self.assertRaisesRegex(ValueError,'not a reviewed'):
                c.publish(forged,core.flash(),expected_sha=h.sha)
            self.assertEqual(c.recover()[0],old)
            # Integrity/ownership pins reject corrupted checkpoint, without
            # selecting a newly guessed version or touching the active core.
            raw=c.path.read_bytes()
            c.path.write_bytes(raw.replace(b'fictional-0',b'fictional-9',1))
            with self.assertRaisesRegex(ValueError,'invalid paired'):
                c.recover()

    def test_external_cas_conflict_stops_owner(self):
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            p,bs,c,core,h,_=self.create(RR,stack,Path(d)/'pc.json')
            h.advance(core.panel)
            concurrent_core=FakeCore(p,core.flash(),core.field)
            concurrent=ResidentPC(c,concurrent_core)
            self.assertEqual(self.choose(concurrent,concurrent_core,TOKEN_BASE+37).kind,'committed')
            next_store=concurrent.store
            self.assertEqual(h.advance(lambda:core.close_request(TOKEN_BASE+111))[0].kind,'faulted')
            self.assertEqual(c.recover()[0],next_store)

if __name__=='__main__':unittest.main()
