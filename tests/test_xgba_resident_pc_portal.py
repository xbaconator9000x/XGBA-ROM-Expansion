"""R120 exact portal-shaped owner fixtures; no commercial cart or gameplay."""
import ctypes,struct,unittest,subprocess,tempfile
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from test_xgba_resident_pc_bag_owner import BagOwner, RR, GG, RAM, IWRAM, FLASH, LCD, SB, BASE
from xgba_resident_pc_multi_owner import MultiOwner,FatalTravel
from xgba_resident_pc_frozen_plan import Event
from xgba_resident_pc_portal import (PORTAL_READY,route_worlds,record_departure,advance_departure,dormant_selection)
from xgba_shared_pc_ledger import checksum,put16,digest
from xgba_paged_pc import make
from xgba_tardis_pair_bag_live import region
import xgba_tardis_rr_bag as rb
import xgba_tardis_ghost_bag as gb

class Adapter:
    def __init__(self,before,guard):
        self.original=before;self.pair=before;self.stage_count=0;self.resolved=[];self.guard=guard
    def capture(self,e):return self.pair
    def stage(self,e,src,before,after):
        assert self.pair==(src,before) and self.guard(2 if e.token==3 else 1,before,after)
        self.stage_count+=1;self.pair=(src,after);return self.stage_count
    def resolve(self,e,sid,src,before,after,published):
        assert sid==self.stage_count and self.pair==(src,after)
        self.resolved.append(published)
        if not published:self.pair=(src,before)

class PortalOwner(unittest.TestCase):
    def setUp(self):
        f=BagOwner();self.addCleanup(f.doCleanups);f.setUp();self.f=f
        flashes={}
        for w in (RR,GG):
            raw=bytearray(f.flashes[w]);a=region(w);layout=rb.RR_LAYOUT if w==RR else gb.FR_LAYOUT
            _,sections=a.checked_sections(raw,layout);x=20 if w==RR else 25
            raw[sections[1]:sections[1]+6]=struct.pack('<hhBB',x,14,3,0)
            put16(raw,sections[1]+0xff6,checksum(raw[sections[1]:sections[1]+layout[1][1]]))
            flashes[w]=bytes(raw)
        self.flashes=flashes
        caches=tuple(replace(c,flash_sha=digest(flashes[c.world])) for c in f.s.caches)
        self.state=make(RR,0,f.s.boxes,f.s.entries,f.bs,caches)
        self.owner=MultiOwner(f.p.path.with_name('portal-owner.json'),f.bs,f.carts,shared_bag=True)
        self.sha=self.owner.initialize(self.state,flashes,bag=f.bag)
        self.event=Event(PORTAL_READY,6,1,1,3,0)
        self.pair=tuple(self.snap(w,flashes[w]) for w in (RR,GG))
        # Native independent full projection guard compiled by R119 harness.
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        root=Path(__file__).resolve().parents[1];p=Path(temp.name)
        (p/'guard.c').write_text('''#include "xgba_pc_joint_guard.h"
bool guard(unsigned p,const uint8_t*a,const uint8_t*b,size_t n){return xgba_pc_joint_guard_portal(p,a,b,n);}
bool selected(unsigned p,const uint8_t*a,const uint8_t*b,size_t n,unsigned s){return xgba_pc_joint_guard_portal_selected(p,a,b,n,s);}
bool departure(unsigned w,unsigned p,uint64_t g,uint32_t v,unsigned mw,unsigned mp,uint64_t mg,uint32_t mv,
               const uint8_t *f,const uint8_t *r,const uint8_t *mf,const uint8_t *mr){
 struct XjDeparture d={0};return xj_departure_begin(&d,w,p,g,f)&&xj_departure_freeze(&d,w,p,g,v,f,r)&&
 xj_departure_matches(&d,mw,mp,mg,mv,mf,mr);
}
''')
        subprocess.run(['cc','-shared','-fPIC','-I',str(root/'integration/mgba'),str(p/'guard.c'),'-o',str(p/'guard.so')],check=True)
        self.native=ctypes.CDLL(str(p/'guard.so'));self.native.guard.argtypes=[ctypes.c_uint,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];self.native.guard.restype=ctypes.c_bool
        self.native.selected.argtypes=self.native.guard.argtypes+[ctypes.c_uint];self.native.selected.restype=ctypes.c_bool
        self.native.departure.argtypes=[ctypes.c_uint,ctypes.c_uint,ctypes.c_uint64,ctypes.c_uint32]*2+[ctypes.c_char_p]*4
        self.native.departure.restype=ctypes.c_bool
        self.adapter=Adapter(self.pair,lambda p,a,b:self.native.guard(p,a,b,len(a)))
    def snap(self,w,raw):
        a=bytearray(self.f.snapshot(w,raw));x=20 if w==RR else 25
        a[SB-BASE:SB-BASE+6]=struct.pack('<hhBB',x,13,3,0)
        return bytes(a)
    def test_portal_uses_existing_destination_cache_and_one_owner(self):
        s,bag,sha=self.owner.travel_portal(self.sha,self.event,self.adapter)
        self.assertEqual((s.active,s.generation,bag.active,bag.generation),(GG,1,GG,1))
        self.assertEqual(s.cache(GG).page,self.state.cache(GG).page)
        self.assertEqual(s.entries,self.state.entries)
        self.assertEqual(bag.shared,self.f.bag.shared);self.assertEqual(bag.buckets,self.f.bag.buckets)
        self.assertEqual(self.adapter.pair[0],self.pair[0]);self.assertEqual(self.adapter.resolved,[True])
        self.assertEqual(self.owner.recover_joint()[2],sha)
        with self.assertRaisesRegex(ValueError,'stale portal'):self.owner.travel_portal(self.sha,self.event,self.adapter)
    def test_exact_native_boarding_scratch_is_not_selector_token(self):
        src, dst = map(bytearray, self.pair)
        # Native source selected Ghost route 3; dormant Ghost coordinates 25,14.
        src[0x370b8:0x370bc]=struct.pack('<HH',3,14)
        dst[0x370b8:0x370bc]=struct.pack('<HH',25,14)
        self.adapter.original=self.adapter.pair=(bytes(src),bytes(dst))
        s,_,_=self.owner.travel_portal(self.sha,self.event,self.adapter)
        self.assertEqual(s.active,GG)
        self.assertEqual(self.adapter.pair[0][0x370b8:0x370bc],struct.pack('<HH',3,14))
        self.assertEqual(self.adapter.pair[1][0x370b8:0x370bc],struct.pack('<HH',25,14))
        bad=bytearray(self.adapter.original[1]);bad[0x370b8:0x370bc]=struct.pack('<HH',0xb001,0xc105)
        self.assertFalse(self.native.guard(2,bytes(bad),bytes(bad),len(bad)))
        bad=bytearray(self.adapter.original[1]);bad[0x370b8]^=1
        self.assertFalse(self.native.guard(2,self.adapter.original[1],bytes(bad),len(bad)))
    def test_exact_same_host_departure_and_native_guard(self):
        source,dest=map(bytearray,self.pair)
        source[0x370b8:0x370bc]=struct.pack('<HH',3,14)
        dest[0x370b8:0x370bc]=struct.pack('<HH',25,14)
        self.adapter.pair=(bytes(source),bytes(dest))
        _,_,sha=self.owner.travel_portal(self.sha,self.event,self.adapter)
        prior=record_departure(self.owner,self.event,sha)
        state,flashes,_,_=self.owner.recover_joint()
        return_event=Event(PORTAL_READY,3,2,2,6,0)
        ret_source=bytearray(self.adapter.pair[1]);ret_source[0x370b8:0x370bc]=struct.pack('<HH',6,14)
        ret_target=self.adapter.pair[0]
        self.adapter.pair=(bytes(ret_source),ret_target)
        self.adapter.guard=lambda p,a,b:self.native.selected(p,a,b,len(a),3)
        self.assertEqual(dormant_selection(self.owner,prior,return_event,state,flashes,sha),3)
        for bad in (replace(prior,host_generation=9),replace(prior,owner_generation=0),
                    replace(prior,owner_sha='x'),replace(prior,flash_sha='x'),
                    replace(prior,selector_sha='x'),replace(prior,source=GG)):
            with self.assertRaises(ValueError):self.owner.travel_portal(sha,return_event,self.adapter,previous_departure=bad)
        with self.assertRaises(ValueError):self.owner.travel_portal(sha,return_event,self.adapter)
        self.assertEqual(self.adapter.stage_count,1)
        after,_,h=self.owner.travel_portal(sha,return_event,self.adapter,previous_departure=prior)
        self.assertEqual((after.active,after.generation),(RR,2))
        self.assertFalse(self.native.guard(1,ret_target,self.adapter.pair[1],len(ret_target)))
        self.assertTrue(self.native.selected(1,ret_target,self.adapter.pair[1],len(ret_target),3))
        self.assertFalse(self.native.selected(1,ret_target,self.adapter.pair[1],len(ret_target),6))
        self.assertEqual(self.owner.recover_joint()[2],h)

    def test_departure_lineage_advances_only_by_active_owner_commit(self):
        from xgba_resident_pc_frozen_plan import SAVE_READY,prepare_save
        from test_xgba_resident_pc_bag_owner import bag_flash
        _,_,sha=self.owner.travel_portal(self.sha,self.event,self.adapter)
        prior=record_departure(self.owner,self.event,sha)
        state,flashes,_,_=self.owner.recover_joint()
        event=Event(SAVE_READY,3,2,2,0,0)
        native=bag_flash(GG,flashes[GG],3,1,gen=2)
        raw=self.f.snapshot(GG,native)
        plan=prepare_save(self.owner,event,raw,sha)
        newsha=self.owner.view(GG).publish(plan.next_store,native,expected_sha=sha,bag_snapshot=raw)
        for bad in (replace(event,state=PORTAL_READY),replace(event,route=6),replace(event,generation=1)):
            with self.assertRaises(ValueError):advance_departure(self.owner,prior,bad,sha,newsha)
        with self.assertRaises(ValueError):advance_departure(self.owner,prior,event,newsha,newsha)
        updated=advance_departure(self.owner,prior,event,sha,newsha)
        state,flashes,_,_=self.owner.recover_joint()
        ret=Event(PORTAL_READY,3,2,2,6,0)
        with self.assertRaises(ValueError):dormant_selection(self.owner,prior,ret,state,flashes,newsha)
        self.assertEqual(dormant_selection(self.owner,updated,ret,state,flashes,newsha),3)
        self.assertEqual(dormant_selection(self.owner,None,ret,state,flashes,newsha),0)

    def test_independent_receipt_freeze_refuses_tamper_and_wrong_lineage(self):
        f=b'f'*32;r=b'r'*32;v=(14<<16)|3
        check=self.native.departure
        self.assertTrue(check(6,3,1,v,6,3,2,v,f,r,f,r))
        for match in [(3,6,2,v),(6,3,3,v),(6,3,2,0),(6,3,1,v),(6,6,2,v)]:
            self.assertFalse(check(6,3,1,v,*match,f,r,f,r))
        self.assertFalse(check(6,3,1,v,6,3,2,v,f,r,b'g'*32,r))
        self.assertFalse(check(6,3,1,v,6,3,2,v,f,r,f,b's'*32))
        self.assertFalse(check(6,3,1,(14<<16)|6,6,3,2,v,f,r,f,r))

    def test_wrong_portal_and_pc_token_refused_before_stage(self):
        for at in (SB-BASE+2,SB-BASE+4,0x370b8,RAM+0x30f0):
            bad=bytearray(self.pair[0]);bad[at]^=1
            self.adapter.pair=(bytes(bad),self.pair[1])
            with self.assertRaises(ValueError):self.owner.travel_portal(self.sha,self.event,self.adapter)
        self.assertEqual(self.adapter.stage_count,0);self.assertEqual(self.owner.recover_joint()[2],self.sha)
    def test_publication_failure_rolls_back_or_stays_frozen(self):
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):self.owner.travel_portal(self.sha,self.event,self.adapter)
        self.assertEqual(self.adapter.pair,self.pair);self.assertEqual(self.adapter.resolved,[False])
        self.assertEqual(self.owner.recover_joint()[2],self.sha)
        from xgba_paged_pc import DurabilityUncertain
        with patch.object(self.owner,'_write_locked',side_effect=DurabilityUncertain('after rename')):
            with self.assertRaises(FatalTravel):self.owner.travel_portal(self.sha,self.event,self.adapter)
        self.assertEqual(self.adapter.resolved,[False]);self.assertNotEqual(self.adapter.pair,self.pair)
    def test_event_wrong_state_route_and_profile(self):
        for bad in (replace(self.event,state=3),replace(self.event,token=6),replace(self.event,profile=3),replace(self.event,magic=1),replace(self.event,generation=0)):
            with self.assertRaises(ValueError):route_worlds(bad)
        self.assertEqual(self.adapter.stage_count,0)

if __name__=='__main__':unittest.main()
