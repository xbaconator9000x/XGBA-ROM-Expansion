"""Fictional full-layout resident event snapshot; no donor/gameplay claim."""
import struct, unittest, ctypes, subprocess, tempfile
from pathlib import Path
from unittest.mock import patch
from xgba_resident_pc_frozen_plan import *
from xgba_paged_pc_live_rr import FIELD_CB,FIELD_COORDS
from test_xgba_resident_pc_multi_owner import Multi
from xgba_resident_pc_frozen_plan import _CEvent
from test_xgba_resident_pc_coordinator import SB,PC,TOKEN_BASE

class Frozen(unittest.TestCase):
    def setUp(self):
        Multi.setUp(self)
        self.lcd=bytes(LCD)
        self.stack.enter_context(patch('xgba_paged_pc_live_rr.FIELD_LCD',digest(self.lcd)))
        self.stack.enter_context(patch('xgba_ghost_shared_pc_request.LCD',digest(self.lcd)))
    def event(self,world,state=READY,token=TOKEN_BASE+111,generation=7):
        route,profile=PROFILES[world]
        return Event(state,route,profile,generation,token if state==READY else 0,0xc105 if state==READY else 0)
    def raw(self,core,token,coords):
        er=bytearray(core.ram(BASE,RAM));ir=bytearray(IWRAM)
        er[SB-BASE:SB-BASE+6]=coords
        er[0x370b8:0x370bc]=struct.pack('<HH',token,0xc105)
        ir[0x30f0:0x30f8]=FIELD_CB
        ir[0x5008:0x500c]=struct.pack('<I',SB)
        ir[0x5010:0x5014]=struct.pack('<I',PC)
        return bytes(er)+bytes(ir)+core.flash()+self.lcd
    def test_rr_plan_only(self):
        a=arm(self.o,self.event(RR,ARMED));e=self.event(RR)
        raw=self.raw(self.rr,e.token,FIELD_COORDS)
        p=prepare(self.o,a,e,raw)
        self.assertEqual((p.page,p.owner_sha,p.snapshot_sha),(110,self.h,digest(raw)))
        self.assertEqual(p.prepared.next_store.cache(RR).page,110)
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))
        self.assertEqual(self.rr.flash(),self.flashes[RR])
    def test_ghost_plan_after_owner_change(self):
        prior=arm(self.o,self.event(RR,ARMED))
        pa,pb=Multi.peers(self)
        moved,h=Multi.trip(self,GG,110,self.h,pa,pb)
        self.gg.load_flash(pb.flash)
        a=arm(self.o,self.event(GG,ARMED));e=self.event(GG,token=TOKEN_BASE+112)
        raw=self.raw(self.gg,e.token,gg.COORDS)
        p=prepare(self.o,a,e,raw)
        self.assertEqual(p.prepared.next_store.cache(GG).page,111)
        self.assertEqual(self.o.recover()[0],moved)
        with self.assertRaisesRegex(ValueError,'stale'):prepare(self.o,prior,e,raw)
    def test_wrong_event_and_snapshot_refused(self):
        a=arm(self.o,self.event(RR,ARMED));e=self.event(RR)
        raw=self.raw(self.rr,e.token,FIELD_COORDS)
        with self.assertRaisesRegex(ValueError,'stale'):prepare(self.o,a,self.event(RR,generation=8),raw)
        with self.assertRaisesRegex(ValueError,'token differs'):prepare(self.o,a,self.event(RR,token=TOKEN_BASE+112),raw)
        with self.assertRaisesRegex(ValueError,'geometry'):prepare(self.o,a,e,raw[:-1])
        f=bytearray(raw);f[RAM+IWRAM]^=1
        with self.assertRaisesRegex(ValueError,'Flash'):prepare(self.o,a,e,bytes(f))
        f=bytearray(raw);f[RAM+0x30f0]^=1
        with self.assertRaisesRegex(ValueError,'safe field'):prepare(self.o,a,e,bytes(f))
        f=bytearray(raw);f[-1]^=1
        with self.assertRaisesRegex(ValueError,'safe field'):prepare(self.o,a,e,bytes(f))
        with self.assertRaisesRegex(ValueError,'route/profile'):arm(self.o,Event(ARMED,3,3,7,0,0))
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))

    def native_fixture(self):
        # Compiled original ABI fixture, not an mGBA donor core.
        csrc=r"""
#include <string.h>
#include "xgba_resident_pc_handoff.h"
#include "xgba_pc_page_guard.h"
static struct XgbaPcEvent now;
static uint8_t raw[XGBA_PC_SNAPSHOT_BYTES];
static uint64_t serial,staged;
static bool fail_ack;
void fail_acknowledgment(void){fail_ack=true;}
void set_event(unsigned state,unsigned route,unsigned profile,uint64_t gen,uint16_t token,uint16_t magic){
 now=(struct XgbaPcEvent){state,route,profile,gen,token,magic};
}
void set_raw(const uint8_t *p){memcpy(raw,p,sizeof raw);}
static uint8_t cold_rr[XGBA_PC_SNAPSHOT_BYTES],cold_gg[XGBA_PC_SNAPSHOT_BYTES];
static unsigned closed;
void set_cold_pair(const uint8_t*r,const uint8_t*g){memcpy(cold_rr,r,sizeof cold_rr);memcpy(cold_gg,g,sizeof cold_gg);}
unsigned closed_count(void){return closed;}
struct XgbaVisual *xgba_resident_pc_open(const uint8_t*r,size_t rn,const uint8_t*g,size_t gn,const uint8_t*rf,size_t rfn,const uint8_t*gf,size_t gfn,unsigned active,char*err,size_t cap){
 (void)err;(void)cap;
 if(!r||!g||!rn||!gn||rfn!=XGBA_PC_FLASH||gfn!=rfn||(active!=6&&active!=3)||
    memcmp(rf,cold_rr+XGBA_PC_FLASH_AT,rfn)||memcmp(gf,cold_gg+XGBA_PC_FLASH_AT,gfn))return NULL;
 now=(struct XgbaPcEvent){XGBA_PC_RECOVERY_READY,active,active==6?1:2,1,0,0};
 return (struct XgbaVisual*)(uintptr_t)1;
}
void xgba_visual_close(struct XgbaVisual*s){if(s)++closed;}
static unsigned frames_step;
static bool fail_step;
unsigned step_count(void){return frames_step;}
void fail_next_step(void){fail_step=true;}
int xgba_visual_step(struct XgbaVisual*s,unsigned keys,unsigned n,uint32_t*out,char*err,size_t cap){
 (void)keys;(void)err;(void)cap;
 if(!s||n!=1||!out||fail_step)return -1;
 ++frames_step;out[0]=0xffaabbcc;return now.route;
}

bool xgba_resident_pc_recovery_snapshot(struct XgbaVisual*s,const struct XgbaPcEvent*e,unsigned route,uint8_t*out,size_t n){
 if(!s||!e||e->state!=XGBA_PC_RECOVERY_READY||now.state!=e->state||n!=sizeof raw||(route!=6&&route!=3))return false;
 memcpy(out,route==6?cold_rr:cold_gg,n);return true;
}
bool xgba_resident_pc_recovery_ack(struct XgbaVisual*s,const struct XgbaPcEvent*e,const uint8_t*r,const uint8_t*g,size_t n){
 if(!s||!e||now.state!=XGBA_PC_RECOVERY_READY||n!=sizeof raw||memcmp(r,cold_rr,n)||memcmp(g,cold_gg,n)||fail_ack)return false;
 now.state=XGBA_PC_IDLE;return true;
}

bool xgba_visual_pc_event(struct XgbaVisual *s,struct XgbaPcEvent *out){if(!s||!out)return false;*out=now;return true;}
bool xgba_visual_pc_snapshot(struct XgbaVisual *s,const struct XgbaPcEvent *e,uint8_t *out,size_t n){
 if(!s||!e||!out||e->state!=now.state||(e->state!=XGBA_PC_READY&&e->state!=XGBA_PC_SAVE_READY)||e->route!=now.route||e->profile!=now.profile||e->generation!=now.generation||e->token!=now.token||e->magic!=now.magic||n!=sizeof raw)return false;
 memcpy(out,raw,n);return true;
}
bool guard(unsigned profile,const uint8_t*a,const uint8_t*b,size_t n){unsigned off;return xgba_pc_page_guard(profile,a,b,n,&off);}
bool xgba_visual_pc_stage(struct XgbaVisual*s,const struct XgbaPcEvent*e,const uint8_t*a,const uint8_t*b,size_t n,uint64_t*id){
 unsigned off;if(!s||!e||!id||staged||!xgba_pc_page_guard(e->profile,a,b,n,&off)||memcmp(a,raw,n))return false;
 memcpy(raw,b,n);*id=staged=++serial;return true;
}
bool xgba_visual_pc_resolve(struct XgbaVisual*s,const struct XgbaPcEvent*e,uint64_t id,const uint8_t*a,const uint8_t*b,size_t n,bool published){
 unsigned off;if(!s||!e||!staged||id!=staged||!xgba_pc_page_guard(e->profile,a,b,n,&off)||memcmp(raw,b,n))return false;
 if(published&&fail_ack)return false;
 if(published){memset(raw+0x370b8,0,4);now.state=XGBA_PC_IDLE;now.token=now.magic=0;}
 else memcpy(raw,a,n);
 staged=0;return true;
}
bool xgba_visual_pc_save_ack(struct XgbaVisual*s,const struct XgbaPcEvent*e,const uint8_t*p,size_t n){
 if(!s||!e||now.state!=XGBA_PC_SAVE_READY||memcmp(p,raw,n)||n!=sizeof raw||fail_ack)return false;
 now.state=XGBA_PC_IDLE;return true;
}

"""
        tmp=self.stack.enter_context(tempfile.TemporaryDirectory())
        src=Path(tmp)/'bridge.c';so=Path(tmp)/'bridge.so';src.write_text(csrc)
        subprocess.run(['cc','-Wall','-Werror','-shared','-fPIC','-I','integration/mgba',str(src),'-o',str(so)],check=True)
        lib=ctypes.CDLL(str(so));lib.set_event.argtypes=[ctypes.c_uint,ctypes.c_uint,ctypes.c_uint,ctypes.c_uint64,ctypes.c_uint16,ctypes.c_uint16]
        lib.set_raw.argtypes=[ctypes.POINTER(ctypes.c_uint8)]
        host=ResidentHandoff(lib,1,self.o)
        a=self.event(RR,ARMED,generation=2**35);e=self.event(RR,generation=2**35)
        def send(x):lib.set_event(x.state,x.route,x.profile,x.generation,x.token,x.magic)
        send(e)
        with self.assertRaisesRegex(ValueError,'without observed arm'):host.poll()
        send(a);self.assertIsNone(host.poll())
        raw=self.raw(self.rr,e.token,FIELD_COORDS);buf=(ctypes.c_uint8*SIZE).from_buffer_copy(raw);lib.set_raw(buf)
        send(e);p=host.poll();self.assertEqual((p.page,p.event.generation),(110,2**35))
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))
        return lib,host,p,raw

    def test_actual_c_abi_fixture(self):
        lib,host,p,raw=self.native_fixture()
        committed=host.commit(p)
        s,f,h=self.o.recover()
        self.assertEqual(h,committed)
        self.assertEqual(s.cache(RR).page,110)
        self.assertEqual(s.entries,self.s.entries)
        self.assertEqual(f[RR],p.prepared.after.flash)
        self.assertEqual(f[GG],self.flashes[GG])
        self.assertIsNone(host.poll())
        with self.assertRaisesRegex(ValueError,'stale'):host.commit(p)

    def cold_fixture(self,corrupt=None):
        lib,_,_,_=self.native_fixture()
        rr_raw=bytearray(self.raw(self.rr,0,FIELD_COORDS));rr_raw[0x370b8:0x370bc]=bytes(4)
        gg_raw=bytearray(self.raw(self.gg,0,gg.COORDS));gg_raw[0x370b8:0x370bc]=bytes(4)
        if corrupt is not None:gg_raw[corrupt]^=1
        ptr=ctypes.POINTER(ctypes.c_uint8)
        lib.set_cold_pair.argtypes=[ptr,ptr]
        lib.set_cold_pair((ctypes.c_uint8*SIZE).from_buffer_copy(rr_raw),(ctypes.c_uint8*SIZE).from_buffer_copy(gg_raw))
        return lib

    def test_cold_open_recovers_both_exact_native_mirrors(self):
        lib=self.cold_fixture()
        host=ResidentHandoff.open_recovered(lib,self.o)
        self.assertEqual(host._last_owner_sha,self.h)
        self.assertEqual(host._current().state,1)
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))
        with self.assertRaisesRegex(ValueError,'already initialized'):host.recover_pair(self.h)
        pixels,frames,receipt=host.step_recovered(0,3)
        self.assertEqual((len(pixels),frames,receipt,lib.step_count()),(240*160*4,3,None,3))
        lib.fail_next_step()
        with self.assertRaisesRegex(ValueError,'native frame refused'):host.step_recovered()
        with self.assertRaisesRegex(ValueError,'faulted'):host.step_recovered()
        self.assertEqual(lib.step_count(),3)
        host.close_recovered();host.close_recovered()
        self.assertEqual(lib.closed_count(),1)


    def test_cold_open_refuses_dormant_alias_and_closes(self):
        lib=self.cold_fixture(PC-BASE)
        with self.assertRaisesRegex(ValueError,'stale native party/PC alias'):ResidentHandoff.open_recovered(lib,self.o)
        self.assertEqual(lib.closed_count(),1)
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))

    def test_cold_open_refuses_stale_or_changed_mirror(self):
        lib=self.cold_fixture(RAM+IWRAM)
        with self.assertRaisesRegex(ValueError,'cold open refused'):ResidentHandoff.open_recovered(lib,self.o)
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))
        lib=self.cold_fixture()
        lib.set_event(RECOVERY_READY,6,1,1,0,0)
        host=ResidentHandoff(lib,1,self.o)
        with self.assertRaisesRegex(ValueError,'stale cold canonical owner'):host.recover_pair('wrong')
        self.assertEqual(host._current().state,RECOVERY_READY)

    def test_cold_open_ack_error_closes_without_owner_mutation(self):
        lib=self.cold_fixture();lib.fail_acknowledgment()
        with self.assertRaisesRegex(ValueError,'acknowledgement refused'):ResidentHandoff.open_recovered(lib,self.o)
        self.assertEqual(lib.closed_count(),1)
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))

    def test_native_guard_rejects_unrelated_bytes(self):
        lib,host,p,raw=self.native_fixture()
        ptr=ctypes.POINTER(ctypes.c_uint8);lib.guard.argtypes=[ctypes.c_uint,ptr,ptr,ctypes.c_size_t];lib.guard.restype=ctypes.c_bool
        projected=p.prepared.candidate+raw[RAM:RAM+IWRAM]+p.prepared.after.flash+raw[-LCD:]
        a=(ctypes.c_uint8*SIZE).from_buffer_copy(raw)
        def guard(data,profile=1):return lib.guard(profile,a,(ctypes.c_uint8*SIZE).from_buffer_copy(data),SIZE)
        self.assertTrue(guard(projected))
        for at in (0x100,0x370b8,RAM+0x30f0,RAM+IWRAM+0x1ffff,SIZE-1):
            b=bytearray(projected);b[at]^=1
            self.assertFalse(guard(b),hex(at))
        self.assertFalse(guard(projected,3))

    def test_ghost_guard_after_canonical_travel(self):
        lib,_,_,_=self.native_fixture()
        pa,pb=Multi.peers(self);moved,h=Multi.trip(self,GG,110,self.h,pa,pb)
        self.gg.load_flash(pb.flash)
        a=arm(self.o,self.event(GG,ARMED));e=self.event(GG,token=TOKEN_BASE+112)
        raw=self.raw(self.gg,e.token,gg.COORDS);p=prepare(self.o,a,e,raw).prepared
        projected=p.candidate+raw[RAM:RAM+IWRAM]+p.after.flash+raw[-LCD:]
        ptr=ctypes.POINTER(ctypes.c_uint8);lib.guard.argtypes=[ctypes.c_uint,ptr,ptr,ctypes.c_size_t];lib.guard.restype=ctypes.c_bool
        before=(ctypes.c_uint8*SIZE).from_buffer_copy(raw);after=(ctypes.c_uint8*SIZE).from_buffer_copy(projected)
        self.assertTrue(lib.guard(2,before,after,SIZE))
        self.assertFalse(lib.guard(1,before,after,SIZE))
        self.assertEqual(self.o.recover()[0],moved)

    def test_cas_failure_rolls_back_frozen_stage(self):
        lib,host,p,raw=self.native_fixture()
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before rename')):
            with self.assertRaises(OSError):host.commit(p)
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))
        buf=(ctypes.c_uint8*SIZE)()
        self.assertTrue(host._snapshot(1,ctypes.byref(host._current()),buf,SIZE))
        self.assertEqual(bytes(buf),raw)

    def test_uncertain_publication_does_not_rollback(self):
        lib,host,p,raw=self.native_fixture()
        with patch('xgba_resident_pc_multi_owner.os.fsync',side_effect=[None,OSError('dir fsync')]):
            with self.assertRaisesRegex(RuntimeError,'publication uncertain'):host.commit(p)
        s,f,h=self.o.recover()
        self.assertEqual(s.cache(RR).page,110)
        self.assertEqual(f[RR],p.prepared.after.flash)
        buf=(ctypes.c_uint8*SIZE)()
        self.assertTrue(host._snapshot(1,ctypes.byref(host._current()),buf,SIZE))
        self.assertEqual(bytes(buf)[RAM+IWRAM:RAM+IWRAM+FLASH],f[RR])

    def test_ack_failure_keeps_durable_owner_and_frozen_stage(self):
        lib,host,p,raw=self.native_fixture();lib.fail_acknowledgment()
        with self.assertRaisesRegex(RuntimeError,'acknowledgment refused'):host.commit(p)
        s,f,h=self.o.recover();self.assertEqual(s.cache(RR).page,110)
        self.assertEqual(f[RR],p.prepared.after.flash)
        buf=(ctypes.c_uint8*SIZE)()
        self.assertTrue(host._snapshot(1,ctypes.byref(host._current()),buf,SIZE))
        self.assertEqual(bytes(buf)[RAM+IWRAM:RAM+IWRAM+FLASH],f[RR])

    def saved_fixture(self):
        lib,host,p,_=self.native_fixture()
        host.commit(p)
        s,flashes,h=self.o.recover()
        # Original fixture simulates a completed native Save generation with
        # a changed local marker and unchanged canonical ownership.
        f=bytearray(flashes[RR]);snap=read(self.ps[RR],self.o.carts[RR].original,flashes[RR])
        from xgba_shared_pc_ledger import checksum,put16
        for offset in snap.sections:struct.pack_into('<I',f,offset+0xffc,snap.generation+1)
        offset=snap.sections[0];f[offset+10]^=1
        put16(f,offset+0xff6,checksum(f[offset:offset+self.ps[RR].layout[0][1]]))
        self.rr.load_flash(bytes(f))
        raw=bytearray(self.raw(self.rr,0,FIELD_COORDS));raw[0x370b8:0x370bc]=bytes(4)
        raw=bytes(raw);e=self.event(RR,SAVE_READY,generation=p.event.generation)
        lib.set_raw((ctypes.c_uint8*SIZE).from_buffer_copy(raw))
        lib.set_event(e.state,e.route,e.profile,e.generation,0,0)
        return lib,host,e,raw,s,flashes,h

    def test_ordinary_save_single_owner_and_no_native_writes(self):
        lib,host,e,raw,s,flashes,h=self.saved_fixture()
        p=host.poll();self.assertIsInstance(p,FrozenSave)
        receipt=host.commit(p);new,f,sha=self.o.recover()
        self.assertEqual(receipt,sha);self.assertEqual(new.entries,s.entries)
        self.assertEqual(new.generation,s.generation+1)
        self.assertEqual(f[RR],p.flash);self.assertEqual(f[GG],flashes[GG])
        self.assertIsNone(host.poll())
        with self.assertRaisesRegex(ValueError,'stale'):host.commit(p)
        self.assertEqual(MultiOwner(self.o.path,self.o.bindings,tuple(self.o.carts.values())).recover(),(new,f,sha))

    def test_ordinary_save_refuses_stale_and_unverified_ram(self):
        lib,host,e,raw,s,f,h=self.saved_fixture()
        with self.assertRaisesRegex(ValueError,'stale'):prepare_save(self.o,e,raw,'wrong')
        altered=bytearray(raw);altered[PC-BASE]^=1
        with self.assertRaisesRegex(ValueError,'stale native party/PC alias'):prepare_save(self.o,e,bytes(altered),h)
        with self.assertRaisesRegex(ValueError,'overlaps'):prepare_save(self.o,e,raw[:0x370b8]+b'1234'+raw[0x370bc:],h)
        self.assertEqual(self.o.recover(),(s,f,h))
        p=host.poll()
        altered=bytearray(raw);altered[100]^=1
        lib.set_raw((ctypes.c_uint8*SIZE).from_buffer_copy(altered))
        with self.assertRaisesRegex(ValueError,'snapshot changed'):host.commit(p)
        self.assertEqual(self.o.recover(),(s,f,h))

    def test_ordinary_save_failed_publish_keeps_native_save_frozen(self):
        lib,host,e,raw,s,f,h=self.saved_fixture();p=host.poll()
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before rename')):
            with self.assertRaises(OSError):host.commit(p)
        self.assertEqual(self.o.recover(),(s,f,h))
        buf=(ctypes.c_uint8*SIZE)()
        self.assertTrue(host._snapshot(1,ctypes.byref(host._current()),buf,SIZE))
        self.assertEqual(bytes(buf),raw)

    def test_ordinary_save_ack_failure_keeps_new_owner_frozen(self):
        lib,host,e,raw,s,f,h=self.saved_fixture();p=host.poll();lib.fail_acknowledgment()
        with self.assertRaisesRegex(RuntimeError,'acknowledgment refused'):host.commit(p)
        new,fl,_=self.o.recover()
        self.assertEqual(new.generation,s.generation+1);self.assertEqual(fl[RR],p.flash)
        self.assertEqual(host._current().value(),e)

if __name__=='__main__':unittest.main()
