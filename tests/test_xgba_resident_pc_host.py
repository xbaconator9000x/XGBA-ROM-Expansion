"""R109 host frame-loop integration on fictional native-shaped fixture.

The real selector coordinator and disk transaction run behind a libretro-like
entrypoint. This is not a claim of new native donor game execution.
"""
import ctypes as C
import subprocess
import struct
import tempfile
import threading
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import test_xgba_resident_pc_coordinator as fixture
from test_xgba_resident_pc_coordinator import RR, GG, TOKEN_BASE, FakeCore
from xgba_shared_pc_ledger import digest
from xgba_resident_pc_host import PCHost, KEYS


class HostTest(unittest.TestCase):
    def test_mandatory_frame_poll_and_cold_reopen(self):
        for world in (RR, GG):
            with self.subTest(world=world), tempfile.TemporaryDirectory() as d, ExitStack() as stack:
                _, _, cp, core, _, cards = fixture.Resident().create(world,stack,Path(d)/'pc.json')
                calls = []
                def run():
                    calls.append(core.key_id)
                    if len(calls)==1: core.panel()
                    elif len(calls)==2: core.close_request(TOKEN_BASE+111)
                core.lib.retro_run = run
                core.close = lambda: calls.append('close')
                with patch('xgba_resident_pc_host.NativeSession',return_value=core) as mount:
                    with PCHost('fixture-core',cp) as host:
                        with self.assertRaisesRegex(ValueError,'another resident'):
                            PCHost('fixture-core',cp)
                        count, notices = host.step('a',3)
                        self.assertEqual(count,3)
                        self.assertEqual(calls,[KEYS['a']+1]*3)
                        self.assertEqual([(n.kind,n.box) for n in notices],
                                         [('armed',None),('committed',111)])
                        self.assertEqual(core.key_id,0)
                    store, raw, _ = cp.recover()
                    self.assertEqual(store.cache(world).page,110)
                    initial = mount.call_args.args[2]
                    self.assertNotEqual(initial,raw)
                fresh = FakeCore(core.profile,raw,core.field)
                fresh.lib.retro_run = lambda:None
                fresh.close = lambda:None
                with patch('xgba_resident_pc_host.NativeSession',return_value=fresh) as mount:
                    with PCHost('fixture-core',cp) as host:
                        self.assertEqual(mount.call_args.args[2],raw)
                        self.assertEqual(host.step(None,2),(2,()))

    def test_real_ctypes_libretro_abi_frame_loop(self):
        # Real shared library and ctypes callbacks; underlying GBA data is
        # still fictional and the selector/LCD pins are test-only overrides.
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            root=Path(d)
            _,_,cp,core,_,_=fixture.Resident().create(RR,stack,root/'pc.json')
            source=Path(__file__).with_name('xgba_resident_pc_libretro_fixture.c')
            lib=root/'fixture.so'
            subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-shared','-fPIC',
                            str(source),'-o',str(lib)],check=True)
            field=digest(bytes(240*160*3))
            panel=digest(bytes([255])*(96*86*3))
            stack.enter_context(patch('xgba_resident_pc_coordinator.FIELD_LCD',field))
            stack.enter_context(patch('xgba_paged_pc_live_rr.FIELD_LCD',field))
            stack.enter_context(patch.object(fixture.rr,'PANEL',panel))
            # Checkpoint profile obtains the reviewed synthetic pins again.
            cp=fixture.Checkpoint(cp.path,cp.bindings,RR,cp.original,cp.cart)
            with PCHost(lib,cp) as host:
                s=host._session # test-only fixture initialization; no public write API
                ram=s.memory[fixture.RAM_BASE][0]
                iwram=s.memory[0x03000000][0]
                C.memmove(ram,core.ram(fixture.RAM_BASE,fixture.RAM_BYTES),fixture.RAM_BYTES)
                C.memmove(ram+fixture.SB-fixture.RAM_BASE,core.coords,len(core.coords))
                C.memmove(iwram+0x30f0,core.callbacks,8)
                C.memmove(iwram+0x5008,struct.pack('<I',fixture.SB),4)
                C.memmove(iwram+0x5010,struct.pack('<I',fixture.PC),4)
                count, notices=host.step('a',3)
                self.assertEqual(count,3)
                self.assertEqual([(n.kind,n.box) for n in notices],
                                 [('armed',None),('committed',111)])
                self.assertEqual((s.lib.fixture_frames(),s.lib.fixture_held()),(3,3))
                state,raw,_=cp.recover()
                self.assertEqual(state.cache(RR).page,110)
                self.assertEqual(raw,s.flash())
                self.assertEqual(host.image().size,(240,160))

    def test_direct_backend_transaction_dispatch(self):
        # The real direct C ABI is tested in xgba_pc_core_smoke. Here verify
        # both selectors use the explicit direct writer instead of libretro.
        for world in (RR, GG):
            with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
                _, _, cp, core, _, _ = fixture.Resident().create(world,stack,Path(d)/'pc.json')
                calls=[];writes=[]
                def frame(key):
                    calls.append(key)
                    if len(calls)==1:core.panel()
                    elif len(calls)==2:core.close_request(TOKEN_BASE+111)
                def flash(raw):
                    writes.append('flash')
                    ptr=core.lib.retro_get_memory_data(0)
                    C.memmove(ptr,raw,len(raw))
                def byte(addr,expected,want):
                    self.assertEqual(core.ram(addr,1),bytes([expected]))
                    writes.append('byte')
                    C.memmove(core.memory[fixture.RAM_BASE][0]+addr-fixture.RAM_BASE,bytes([want]),1)
                core.run_frame=frame
                core.pc_write_flash=flash
                core.pc_compare_byte=byte
                core.close=lambda:None
                with patch('xgba_pc_direct_core.DirectCore',return_value=core):
                    with PCHost('direct-fixture',cp,direct=True) as host:
                        count,notices=host.step('a',3)
                        self.assertEqual(count,3)
                        self.assertEqual([(n.kind,n.box) for n in notices],
                                         [('armed',None),('committed',111)])
                        self.assertEqual(calls,['a']*3)
                        self.assertIn('flash',writes);self.assertIn('byte',writes)
                        store,raw,_=cp.recover()
                        self.assertEqual(store.cache(world).page,110)
                        self.assertEqual(raw,core.flash())

    def test_fault_halts_and_thread_guards(self):
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            _,_,cp,core,_,_ = fixture.Resident().create(RR,stack,Path(d)/'pc.json')
            calls=[]
            def run():
                calls.append(core.key_id)
                raise RuntimeError('fixture error')
            core.lib.retro_run = run
            core.close = lambda:None
            with patch('xgba_resident_pc_host.NativeSession',return_value=core):
                with PCHost('fixture-core',cp) as host:
                    errors=[]
                    def worker():
                        try: host.step()
                        except ValueError as e: errors.append(str(e))
                    t=threading.Thread(target=worker);t.start();t.join()
                    self.assertRegex(errors[0],'wrong worker')
                    with self.assertRaises(ValueError):host.step('invalid')
                    self.assertEqual(calls,[])
                    count,notice=host.step('a',20)
                    self.assertEqual((count,notice[0].kind),(0,'faulted'))
                    self.assertEqual(core.key_id,0)
                    self.assertEqual(host.step(None,10)[0],0)
                    self.assertEqual(len(calls),1)


if __name__=='__main__':unittest.main()
