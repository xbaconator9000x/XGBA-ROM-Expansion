"""R113 fictional two-native-layout owner transaction acceptance.

The actual ResidentPC selector service is used with a fictional native-shaped
snapshot; no ROM, emulator, donor gameplay, or native TARDIS hook is involved.
"""
import tempfile, unittest
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from xgba_resident_pc_multi_owner import *
from xgba_resident_pc_coordinator import Profile as SelectorProfile, ResidentPC
from xgba_shared_pc_ledger import Profile as NativeProfile
from xgba_shared_pc_rr_ghost import RR_LAYOUT, FR_LAYOUT
from xgba_paged_pc import Cache, entry, Logical
from xgba_paged_pc_live_rr import FIELD_LCD, FIELD_COORDS
from test_xgba_resident_pc_coordinator import (ORIGIN,CART,PANEL,FakeCore,SB,PC,
    bindings,name_flash,fixture,TOKEN_BASE)
from test_xgba_shared_pc_ledger import Peer
from xgba_shared_pc_live import Aliases, _slices, BASE, RAM

def seed(world,p,bs):
    cards=[b.revision(0).view(world).parties[0] for b in bs]
    return name_flash(p,fixture(p,[cards[0]]),0)

def ram(p,raw):
    out=bytearray(RAM)
    for a,data in _slices(read(p,ORIGIN,raw),Aliases(SB,PC)):
        out[a-BASE:a-BASE+len(data)]=data
    return bytes(out)

class Multi(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.bs=bindings()
        self.ps={w:NativeProfile(w,RR_LAYOUT if w==RR else FR_LAYOUT,58 if w==RR else 80,
               30,33064 if w==RR else 33604,lambda rom,f:require(rom==ORIGIN,'fixture donor drift'))
               for w in (RR,GG)}
        # Fictional selector pins only; production never uses these.
        fields={RR:FIELD_LCD,GG:gg.LCD}
        px={RR:SelectorProfile(RR,digest(CART),fields[RR],digest(PANEL),rr.PANEL_CROP,FIELD_COORDS,
                               self.ps[RR],rr.gate,rr.Receiver),
            GG:SelectorProfile(GG,digest(CART),fields[GG],digest(PANEL),gg.CROP,gg.COORDS,
                               self.ps[GG],gg.gate,gg.Receiver)}
        for target,value in [('xgba_resident_pc_multi_owner.reviewed',lambda w,h:px[w]),
                             ('xgba_resident_pc_coordinator.profiles',lambda:{RR:self.ps[RR]}),
                             ('xgba_paged_pc_live_rr.profiles',lambda:{RR:self.ps[RR]}),
                             ('xgba_rr_shared_pc_numeric_request.NUM_CART',digest(CART)),
                             ('xgba_rr_shared_pc_numeric_request.PANEL',digest(PANEL)),
                             ('xgba_ghost_shared_pc_request.PROFILE',self.ps[GG]),
                             ('xgba_ghost_shared_pc_request.CART',digest(CART)),
                             ('xgba_ghost_shared_pc_request.PANEL',digest(PANEL))]:
            self.stack.enter_context(patch(target,value))
        folder=self.stack.enter_context(tempfile.TemporaryDirectory())
        self.o=MultiOwner(Path(folder)/'owner.json',self.bs,tuple(Cart(w,ORIGIN,CART) for w in self.ps))
        self.flashes={w:seed(w,p,self.bs) for w,p in self.ps.items()}
        caches=tuple(Cache(w,0,30,1,digest(f),observe(read(self.ps[w],ORIGIN,f),self.bs),0)
                     for w,f in self.flashes.items())
        self.s=make(RR,0,120,(entry(self.bs[0],0,Logical('party',0)),
                            entry(self.bs[1],0,Logical('box',3301))),self.bs,caches)
        self.h=self.o.initialize(self.s,self.flashes)
        self.rr=FakeCore(self.ps[RR],self.flashes[RR],fields[RR])
        self.gg=FakeCore(self.ps[GG],self.flashes[GG],fields[GG])
        self.host=ResidentPC(self.o.view(RR),self.rr)
    def choose(self,host,core,page):
        self.assertEqual(host.advance(core.panel)[0].kind,'armed')
        self.assertEqual(host.advance(lambda:core.close_request(TOKEN_BASE+page+1))[0].box,page+1)
    def peers(self):
        s,f,h=self.o.recover()
        return tuple(Peer(f[w],ram(self.ps[w],f[w])) for w in (s.active,GG if s.active==RR else RR))
    def trip(self,dest,page,h,a,b):
        return self.o.travel(dest,page,h,a,b,Aliases(SB,PC),Aliases(SB,PC))
    def test_selector_travel_reverse_uses_one_owner(self):
        self.choose(self.host,self.rr,110)
        old,mirrors,h=self.o.recover()
        self.assertEqual(old.cache(RR).page,110)
        a,b=self.peers()
        moved,h2=self.trip(GG,110,h,a,b)
        self.assertEqual(moved.entries,self.s.entries)
        self.assertEqual(self.o.recover(),(moved,{RR:a.flash,GG:b.flash},h2))
        self.assertEqual(a.flash,mirrors[RR]);self.assertEqual(a.writes,0)
        self.assertEqual(read(self.ps[GG],ORIGIN,b.flash).boxed[0][0],1)
        with self.assertRaisesRegex(ValueError,'inactive'):self.o.view(RR).recover()
        self.gg.load_flash(b.flash)
        gghost=ResidentPC(self.o.view(GG),self.gg)
        self.choose(gghost,self.gg,111)
        current,_,h3=self.o.recover()
        self.assertEqual(current.cache(GG).page,111)
        # Return to old dormant RR mirror, possibly with a different page.
        a,b=self.peers();returned,h4=self.trip(RR,110,h3,a,b)
        self.assertEqual(returned.entries,self.s.entries)
        self.assertEqual(returned.generation,4)
        self.assertEqual(self.o.recover(),(returned,{GG:a.flash,RR:b.flash},h4))
        self.assertEqual(read(self.ps[RR],ORIGIN,b.flash).boxed[0][0],1)
        with self.assertRaisesRegex(ValueError,'stale'):self.trip(GG,110,h,a,b)
    def test_partial_apply_rolls_back_and_no_publish(self):
        a,b=self.peers();prior=b.flash,b.ram;b.fail=True
        with self.assertRaisesRegex(ValueError,'target RAM refused'):self.trip(GG,110,self.h,a,b)
        self.assertEqual((b.flash,b.ram),prior)
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))
    def test_interrupted_write_and_dormant_mismatch(self):
        a,b=self.peers();prior=b.flash,b.ram
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before rename')):
            with self.assertRaises(OSError):self.trip(GG,110,self.h,a,b)
        self.assertEqual((b.flash,b.ram),prior)
        self.assertEqual(self.o.recover(),(self.s,self.flashes,self.h))
        b.flash=b'\0'*FLASH
        with self.assertRaisesRegex(ValueError,'changed dormant'):self.trip(GG,110,self.h,a,b)
        self.assertEqual(a.writes,0)
    def test_stale_selector_and_reopened_owner(self):
        # A previously mounted PC host must not advance after another world
        # owns the same canonical document. No separate PC file is created.
        a,b=self.peers();new,h=self.trip(GG,110,self.h,a,b)
        self.assertEqual(self.host.advance(self.rr.panel)[0].kind,'faulted')
        self.assertEqual(self.o.recover()[0],new)
        reopened=MultiOwner(self.o.path,self.bs,tuple(self.o.carts.values()))
        self.assertEqual(reopened.recover(),self.o.recover())
        with self.assertRaisesRegex(ValueError,'already exists'):
            reopened.initialize(self.s,self.flashes)
        self.assertEqual(reopened.recover()[2],h)
    def test_origin_only_not_multi_world_adapter(self):
        # Origin-only R111 cart intentionally excludes all cross-world views.
        # This guard cannot be relaxed by claiming another route is dormant.
        with patch('xgba_resident_pc_multi_owner.reviewed',
                   lambda w,h:SelectorProfile(w,gg.ORIGIN_CART,'','',(),b'',self.ps[w],None,None)):
            with self.assertRaisesRegex(ValueError,'origin-only'):
                MultiOwner(self.o.path,self.bs,tuple(self.o.carts.values()))
    def test_uncertain_publication_never_reverts(self):
        a,b=self.peers()
        with patch('xgba_resident_pc_multi_owner.os.fsync',side_effect=[None,OSError('dir fsync')]):
            with self.assertRaisesRegex(FatalTravel,'publication uncertain'):self.trip(GG,110,self.h,a,b)
        s,fl,_=self.o.recover()
        self.assertEqual(s.active,GG)
        self.assertEqual(fl[GG],b.flash)
        self.assertEqual(s.entries,self.s.entries)

if __name__=='__main__':unittest.main()
