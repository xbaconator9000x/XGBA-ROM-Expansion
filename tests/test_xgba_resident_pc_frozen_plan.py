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

    def test_actual_c_abi_fixture(self):
        # Compiled original ABI fixture, not an mGBA donor core.
        csrc=r"""
#include <string.h>
#include "xgba_resident_pc_handoff.h"
static struct XgbaPcEvent now;
static uint8_t raw[XGBA_PC_SNAPSHOT_BYTES];
void set_event(unsigned state,unsigned route,unsigned profile,uint64_t gen,uint16_t token,uint16_t magic){
 now=(struct XgbaPcEvent){state,route,profile,gen,token,magic};
}
void set_raw(const uint8_t *p){memcpy(raw,p,sizeof raw);}
bool xgba_visual_pc_event(struct XgbaVisual *s,struct XgbaPcEvent *out){if(!s||!out)return false;*out=now;return true;}
bool xgba_visual_pc_snapshot(struct XgbaVisual *s,const struct XgbaPcEvent *e,uint8_t *out,size_t n){
 if(!s||!e||!out||e->state!=XGBA_PC_READY||e->route!=now.route||e->profile!=now.profile||e->generation!=now.generation||e->token!=now.token||e->magic!=now.magic||n!=sizeof raw)return false;
 memcpy(out,raw,n);return true;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'bridge.c';so=Path(tmp)/'bridge.so';src.write_text(csrc)
            subprocess.run(['cc','-shared','-fPIC','-I','integration/mgba',str(src),'-o',str(so)],check=True)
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
            with self.assertRaisesRegex(ValueError,'without observed arm'):host.poll()
            self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))

if __name__=='__main__':unittest.main()
