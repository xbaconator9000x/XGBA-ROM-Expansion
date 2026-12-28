"""R120 exact portal-shaped owner fixtures; no commercial cart or gameplay."""
import ctypes,struct,unittest,subprocess,tempfile
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from test_xgba_resident_pc_bag_owner import BagOwner, RR, GG, RAM, IWRAM, FLASH, LCD, SB, BASE
from xgba_resident_pc_multi_owner import MultiOwner,FatalTravel
from xgba_resident_pc_frozen_plan import Event
from xgba_resident_pc_portal import PORTAL_READY,route_worlds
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
        (p/'guard.c').write_text('#include "xgba_pc_joint_guard.h"\nbool guard(unsigned p,const uint8_t*a,const uint8_t*b,size_t n){return xgba_pc_joint_guard_portal(p,a,b,n);}')
        subprocess.run(['cc','-shared','-fPIC','-I',str(root/'integration/mgba'),str(p/'guard.c'),'-o',str(p/'guard.so')],check=True)
        self.native=ctypes.CDLL(str(p/'guard.so'));self.native.guard.argtypes=[ctypes.c_uint,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];self.native.guard.restype=ctypes.c_bool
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
