import ctypes as C
import struct,unittest
from types import SimpleNamespace
from unittest.mock import patch
from dataclasses import replace
from xgba_paged_pc_live_rr import *
from xgba_paged_pc_live_rr import _write_ram_changes
from xgba_paged_pc import Cache,Logical,entry,make
from xgba_shared_pc_ledger import Binding,Revision,View,Owned,Position
from xgba_shared_pc_live import Change

class FakeField:
    def __init__(self):
        self.buf=SimpleNamespace(raw=b'fixture-rom');self.key_id=0
        self.lcd=FIELD_LCD;self.callbacks=FIELD_CB;self.coords=FIELD_COORDS
        self.sb=0x0202552c;self.pc=0x02029314
        self.storage=C.create_string_buffer(RAM_BYTES)
        self.C=C;self.memory={RAM_BASE:(C.addressof(self.storage),RAM_BYTES)}
    def lcd_hash(self):return self.lcd
    def ram(self,addr,size):
        if addr==0x030030f0:return self.callbacks
        if addr==0x03005008:return struct.pack('<I',self.sb)
        if addr==0x03005010:return struct.pack('<I',self.pc)
        if addr==self.sb and size==6:return self.coords
        return C.string_at(C.addressof(self.storage)+addr-RAM_BASE,size)

class LiveRR(unittest.TestCase):
    def test_field_callback_pair_alone_insufficient(self):
        s=FakeField();r=b'fixture-rom'
        with patch('xgba_paged_pc_live_rr.RR_CART',digest(r)):
            self.assertEqual(field_aliases(s,r),Aliases(s.sb,s.pc))
            s.lcd='0'*64
            with self.assertRaisesRegex(ValueError,'menu/script'):field_aliases(s,r)
            s.lcd=FIELD_LCD;s.key_id=1
            with self.assertRaisesRegex(ValueError,'menu/script'):field_aliases(s,r)
            s.key_id=0;s.coords=b'\0'*6
            with self.assertRaisesRegex(ValueError,'coordinates'):field_aliases(s,r)
            s.coords=FIELD_COORDS;s.callbacks=b'\0'*8
            with self.assertRaises(ValueError):field_aliases(s,r)
            s.callbacks=FIELD_CB
            with self.assertRaisesRegex(ValueError,'cartridge'):field_aliases(s,b'other')
    def test_partial_native_rollback_only_known_changes(self):
        s=FakeField();a=RAM_BASE+100;b=RAM_BASE+101
        changes=(Change(a,0,1),Change(b,0,2))
        _write_ram_changes(s,changes[:1])
        self.assertEqual(s.ram(a,2),b'\1\0')
        _write_ram_changes(s,changes,reverse=True)
        self.assertEqual(s.ram(a,2),b'\0\0')
        C.memmove(C.addressof(s.storage)+100,b'\3',1)
        with self.assertRaisesRegex(ValueError,'unexplained'):_write_ram_changes(s,changes,reverse=True)
        self.assertEqual(s.ram(a,2),b'\3\0')
    def test_request_generation_binding_and_replay_preflight(self):
        card=b'PCMON123'+bytes(92)
        b=Binding(card[:8].hex(),RR,'fixture',(Revision(0,card,(View(RR,(card,),card[:58]),)),))
        c=Cache(RR,0,30,7,'1'*64,(Owned(b.identity,0,Position('party',0)),),3)
        state=make(RR,3,120,(entry(b,0,Logical('party',0)),),(b,),(c,))
        req=issue(state,(b,),110)
        self.assertEqual((req.generation,req.native_sha,req.page),(3,'1'*64,110))
        with self.assertRaises(ValueError):issue(state,(b,),-1)
        for bad in (replace(req,generation=2),replace(req,owner_sha='0'*64),replace(req,native_sha='0'*64)):
            with self.assertRaisesRegex(ValueError,'stale/altered'):execute(state,(b,),bad,b'',b'',None,None)
