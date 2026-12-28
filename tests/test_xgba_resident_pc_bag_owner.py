"""Original native-layout fixture: actual codecs, no donor or gameplay claim."""
import json,struct,unittest
from dataclasses import replace
from unittest.mock import patch
from xgba_resident_pc_multi_owner import *
from xgba_resident_pc_frozen_plan import *
from xgba_resident_pc_coordinator import check_snapshot
from xgba_shared_pc_ledger import checksum, put16
from xgba_shared_pc_live import Aliases,_slices
from xgba_paged_pc import Cache
from test_xgba_resident_pc_multi_owner import Multi
from test_xgba_resident_pc_coordinator import SB,PC,CART
from xgba_paged_pc_live_rr import FIELD_CB,FIELD_COORDS
from xgba_tardis_pair_bag_live import region
import xgba_tardis_rr_bag as rb
import xgba_tardis_ghost_bag as gb

SB2=0x02020000
def bag_flash(world,raw,qty,keyitem=0,gen=None,*,pockets=None):
    """Explicit original fictional pockets, not a found commercial save."""
    a=bytearray(raw);code=region(world);pockets=pockets or {}
    if world==RR:
        g,sections=rb.checked_sections(raw,rb.RR_LAYOUT);ix=rb.offsets(sections)
        for i in ix:a[i]=0
        for i in (30,31):a[i*4096+0xff0:(i+1)*4096]=bytes(16)
        def write(name,rows):
            off,count,_=rb.FIELDS[name]
            for at,val in zip(ix[off:off+4*count],b''.join(struct.pack('<HH',*r) for r in rows+[(0,0)]*(count-len(rows)))):a[at]=val
        write('balls',[(4,qty)] if qty else [])
        write('keys',[(364,1)] if keyitem else [])
        for name,rows in pockets.items():write(name,rows)
    else:
        g,sections=gb.checked_sections(raw,gb.FR_LAYOUT);key=0x1234
        put16(a,sections[0]+gb.KEY,key)
        for name,(off,count,_) in gb.FIELDS.items():
            rows=pockets.get(name,[(4,qty)] if name=='balls' and qty else [(68,1)] if name=='key' and keyitem else [])
            data=b''.join(struct.pack('<HH',i,q^key) for i,q in rows+[(0,0)]*(count-len(rows)))
            a[sections[1]+off:sections[1]+off+len(data)]=data
    a[sections[1]:sections[1]+6]=FIELD_COORDS if world==RR else gg.COORDS
    layout=rb.RR_LAYOUT if world==RR else gb.FR_LAYOUT
    for sid,at in sections.items():
        put16(a,at+0xff6,checksum(a[at:at+layout[sid][1]]))
        if gen is not None:struct.pack_into('<I',a,at+0xffc,gen)
    return bytes(a)

class FrozenPeer:
    def __init__(self,snapshot):self.raw=snapshot;self.writes=0;self.fail=False
    def read_snapshot(self):return self.raw
    def write_flash(self,f):
        self.writes+=1;self.raw=self.raw[:RAM+IWRAM]+f+self.raw[-LCD:]
    def write_changes(self,changes):
        self.writes+=1;a=bytearray(self.raw)
        for j,c in enumerate(changes):
            at=c.address-BASE;assert a[at]==c.before;a[at]=c.after
            if self.fail and j==0:
                self.raw=bytes(a);self.fail=False;return False
        self.raw=bytes(a)

class BagOwner(unittest.TestCase):
    def setUp(self):
        Multi.setUp(self)
        # Only exact ROM admission is replaced; real bag slot decoders,
        # native geometry/CRC, encryption and canonical mapping remain.
        roms={}
        for w,code in ((RR,rb),(GG,gb)):
            fake=bytearray(44*750)
            for item,pocket in [(4,3),(13,1),(364,2),(68,2),(1,3),(2,3),(3,3),(5,3),(6,3),(14,1)]:
                if w==RR:
                    pocket=rb.FIELDS['balls' if pocket==3 else 'items' if pocket==1 else 'keys'][2]
                fake[item*44+26]=pocket
            roms[w]=bytes(fake)
            self.stack.enter_context(patch.object(code,'BASE',0))
            self.stack.enter_context(patch.object(code,'validate_rom',lambda rom:None))
        profiles={w:replace(self.ps[w],validate=lambda rom,f:None) for w in (RR,GG)}
        px={w:replace(self.o.profiles[w],native=profiles[w]) for w in (RR,GG)}
        self.stack.enter_context(patch('xgba_resident_pc_multi_owner.reviewed',lambda w,h:px[w]))
        self.stack.enter_context(patch('xgba_ghost_shared_pc_request.PROFILE',profiles[GG]))
        self.stack.enter_context(patch('xgba_paged_pc_live_rr.FIELD_LCD',digest(bytes(LCD))))
        self.stack.enter_context(patch('xgba_ghost_shared_pc_request.LCD',digest(bytes(LCD))))
        # Inactive RR/GG local custody survives, but its stale shared stack
        # must not become a second canonical owner.
        self.carts=tuple(Cart(w,roms[w],CART) for w in (RR,GG))
        self.p=MultiOwner(self.o.path.with_name('joint-owner.json'),self.bs,self.carts,shared_bag=True)
        self.flashes={RR:bag_flash(RR,self.flashes[RR],10,1),GG:bag_flash(GG,self.flashes[GG],90,1)}
        caches=tuple(replace(c,flash_sha=digest(self.flashes[c.world])) for c in self.s.caches)
        self.s=make(RR,0,self.s.boxes,self.s.entries,self.bs,caches)
        self.bag=self.p._seed_bag(self.s,self.flashes)
        self.assertEqual(self.bag.shared,(('item:POKE_BALL','single-use',10),))
        # Explicitly reviewed earlier escrow is independent from the dormant
        # mirror. Do not synthesize it from any game-local raw TM ID.
        self.bag=replace(self.bag,shared=(*self.bag.shared,('tm:THUNDERBOLT','reusable',1)))
        self.h=self.p.initialize(self.s,self.flashes,bag=self.bag)
    def snapshot(self,w,flash,token=0):
        c=self.p.carts[w];p=self.p.profiles[w].native;native=read(p,c.original,flash)
        a=bytearray(RAM);i=bytearray(IWRAM)
        for address,values in _slices(native,Aliases(SB,PC)):a[address-BASE:address-BASE+len(values)]=values
        a[SB-BASE:SB-BASE+6]=flash[native.sections[1]:native.sections[1]+6]
        a[SB2-BASE:SB2-BASE+14]=flash[native.sections[0]:native.sections[0]+14]
        i[0x30f0:0x30f8]=FIELD_CB;struct.pack_into('<III',i,0x5008,SB,SB2,PC)
        struct.pack_into('<HH',a,0x370b8,token,0xc105 if token else 0)
        code=region(w);_,_,_,arrays=code.slots(c.original,flash)
        fields={n:(SB+off,count) for n,(off,count,_) in gb.FIELDS.items()} if w==GG else {n:(addr,count) for n,addr,count in rb.POCKETS}
        key=0x5678 if w==GG else 0
        if w==GG:put16(a,SB2-BASE+gb.KEY,key)
        for n,(addr,count) in fields.items():
            raw=b''.join(struct.pack('<HH',it,q^key) for it,q in arrays[n]);a[addr-BASE:addr-BASE+len(raw)]=raw
        return bytes(a)+bytes(i)+flash+bytes(LCD)
    def page(self):
        arm1=arm(self.p,Event(ARMED,6,1,7,0,0))
        event=Event(READY,6,1,7,0xb06f,0xc105)
        raw=self.snapshot(RR,self.flashes[RR],event.token)
        prepared=prepare(self.p,arm1,event,raw).prepared
        target=prepared.candidate+raw[RAM:RAM+IWRAM]+prepared.after.flash+raw[-LCD:]
        return prepared,target
    def test_pc_page_and_bag_share_one_generation(self):
        prepared,target=self.page()
        with self.assertRaisesRegex(ValueError,'exact live Flash witness'):
            self.p.view(RR).publish(prepared.next_store,prepared.after.flash,expected_sha=self.h)
        h=self.p.view(RR).publish(prepared.next_store,prepared.after.flash,expected_sha=self.h,bag_snapshot=target)
        s,f,sha,bag=self.p.recover_joint()
        self.assertEqual((s.generation,bag.generation,sha),(1,1,h));self.assertEqual(bag.shared,self.bag.shared)
        self.assertEqual(bag.buckets,self.bag.buckets);self.assertEqual(f[GG],self.flashes[GG])
        restored=MultiOwner(self.p.path,self.bs,self.carts,shared_bag=True)
        self.assertEqual(restored.recover_joint(),(s,f,sha,bag))
        with self.assertRaisesRegex(ValueError,'schema'):MultiOwner(self.p.path,self.bs,self.carts).recover()
    def test_ordinary_save_quantity_and_local_keys_with_escrow(self):
        new=bag_flash(RR,self.flashes[RR],3,0,gen=2)
        raw=self.snapshot(RR,new)
        fp=prepare_save(self.p,Event(SAVE_READY,6,1,7,0,0),raw,self.h)
        got=self.p.view(RR).publish(fp.next_store,new,expected_sha=self.h,bag_snapshot=raw)
        s,flashes,h,bag=self.p.recover_joint()
        self.assertEqual((s.generation,bag.generation,h),(1,1,got))
        self.assertEqual(bag.shared,(('item:POKE_BALL','single-use',3),('tm:THUNDERBOLT','reusable',1)))
        self.assertEqual(dict(bag.buckets)[RR],())
        self.assertEqual(dict(bag.buckets)[GG],(('key',68,1),))
        self.assertEqual(flashes[GG],self.flashes[GG])
        self.assertEqual(s.entries,self.s.entries)
    def test_live_bag_alias_and_dormant_key_rejected(self):
        new=bag_flash(RR,self.flashes[RR],3,1,gen=2)
        raw=bytearray(self.snapshot(RR,new));raw[0x3c354+2]^=1
        with self.assertRaisesRegex(ValueError,'pocket mirror'):prepare_save(self.p,Event(SAVE_READY,6,1,7,0,0),bytes(raw),self.h)
        ghost=bytearray(self.snapshot(GG,self.flashes[GG]));ghost[SB-BASE+gb.FIELDS['key'][0]+2]^=1
        with self.assertRaisesRegex(ValueError,'pocket mirror'):self.p.verify_bag_snapshot(GG,bytes(ghost))
        with self.assertRaisesRegex(ValueError,'unified native route'):self.p.travel(GG,0,self.h,None,None,None,None)
        self.assertEqual(self.p.recover_joint(),(self.s,self.flashes,self.h,self.bag))
    def test_failed_atomic_replacement_does_not_publish_either_owner(self):
        new=bag_flash(RR,self.flashes[RR],3,1,gen=2);raw=self.snapshot(RR,new)
        fp=prepare_save(self.p,Event(SAVE_READY,6,1,7,0,0),raw,self.h)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before rename')):
            with self.assertRaises(OSError):self.p.view(RR).publish(fp.next_store,new,expected_sha=self.h,bag_snapshot=raw)
        self.assertEqual(self.p.recover_joint(),(self.s,self.flashes,self.h,self.bag))
    def test_joint_roundtrip_uses_active_bag_and_single_owner(self):
        rr_peer=FrozenPeer(self.snapshot(RR,self.flashes[RR]))
        gg_peer=FrozenPeer(self.snapshot(GG,self.flashes[GG]))
        source=rr_peer.raw
        s,bag,h=self.p.travel_joint(GG,110,self.h,rr_peer,gg_peer)
        self.assertEqual((s.active,s.generation,bag.active,bag.generation),(GG,1,GG,1))
        self.assertEqual(rr_peer.raw,source);self.assertEqual(rr_peer.writes,0)
        self.assertEqual(gb.capture(self.p.carts[GG].original,gg_peer.raw[RAM+IWRAM:RAM+IWRAM+FLASH])[0],(('item:POKE_BALL','single-use',10),))
        self.assertEqual(bag.shared,self.bag.shared)
        self.assertEqual(s.entries,self.s.entries)
        # Genuine save semantics exercised on the original native-layout
        # fixture: active Ghost loses seven balls; inactive RR still has ten.
        f=self.p.recover_joint()[1]
        new=bag_flash(GG,f[GG],3,1,gen=2);raw=self.snapshot(GG,new)
        fp=prepare_save(self.p,Event(SAVE_READY,3,2,8,0,0),raw,h)
        h=self.p.view(GG).publish(fp.next_store,new,expected_sha=h,bag_snapshot=raw)
        gg_peer.raw=raw
        back,b,h2=self.p.travel_joint(RR,110,h,gg_peer,rr_peer)
        self.assertEqual((back.active,back.generation,b.active,b.generation),(RR,3,RR,3))
        self.assertEqual(b.shared,(('item:POKE_BALL','single-use',3),('tm:THUNDERBOLT','reusable',1)))
        self.assertEqual(rb.capture(self.p.carts[RR].original,rr_peer.raw[RAM+IWRAM:RAM+IWRAM+FLASH])[0],(('item:POKE_BALL','single-use',3),))
        self.assertEqual(dict(b.buckets),dict(self.bag.buckets))
        self.assertEqual(back.entries,self.s.entries)
        self.assertEqual(self.p.recover_joint()[2],h2)
    def test_joint_partial_apply_and_publication_rollback(self):
        src=FrozenPeer(self.snapshot(RR,self.flashes[RR]));dst=FrozenPeer(self.snapshot(GG,self.flashes[GG]))
        old=(src.raw,dst.raw);dst.fail=True
        with self.assertRaisesRegex(ValueError,'target RAM refused'):self.p.travel_joint(GG,110,self.h,src,dst)
        self.assertEqual((src.raw,dst.raw),old)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before rename')):
            with self.assertRaises(OSError):self.p.travel_joint(GG,110,self.h,src,dst)
        self.assertEqual((src.raw,dst.raw),old);self.assertEqual(src.writes,0)
        self.assertEqual(self.p.recover_joint(),(self.s,self.flashes,self.h,self.bag))
    def test_joint_uncertain_publication_never_rolls_back(self):
        src=FrozenPeer(self.snapshot(RR,self.flashes[RR]));dst=FrozenPeer(self.snapshot(GG,self.flashes[GG]))
        with patch('xgba_resident_pc_multi_owner.os.fsync',side_effect=[None,OSError('dir fsync')]):
            with self.assertRaisesRegex(FatalTravel,'publication uncertain'):self.p.travel_joint(GG,110,self.h,src,dst)
        s,f,h,b=self.p.recover_joint();self.assertEqual(s.active,GG);self.assertEqual(b.generation,s.generation)
        self.assertEqual(dst.raw[RAM+IWRAM:RAM+IWRAM+FLASH],f[GG]);self.assertEqual(src.writes,0)

    def test_durable_payload_and_registry_mismatch_fail_closed(self):
        d=json.loads(self.p.path.read_bytes());d['payload']['bag']['generation']=9;d['sha256']=digest(stable(d['payload']))
        self.p.path.write_bytes(stable(d))
        with self.assertRaisesRegex(ValueError,'generation'):self.p.recover_joint()

if __name__=='__main__':unittest.main()
