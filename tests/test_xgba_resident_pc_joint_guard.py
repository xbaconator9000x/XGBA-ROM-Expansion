"""R119 independently compile the production C destination projection guard.

Use actual R118 owner-generated native-shaped snapshots and codecs, never a
commercial cart, guessed portal admission, or native gameplay claim.
"""
import ctypes, os, pathlib, subprocess, tempfile, unittest
import test_xgba_resident_pc_bag_owner as fixture
from test_xgba_resident_pc_bag_owner import FrozenPeer, bag_flash, RR, GG, RAM, IWRAM, FLASH, LCD, SB, BASE
from xgba_resident_pc_frozen_plan import Event, SAVE_READY, prepare_save
from xgba_shared_pc_ledger import checksum, put16

ROOT=pathlib.Path(__file__).resolve().parents[1]
class NativeJointGuard(unittest.TestCase):
    def setUp(self):
        owner=fixture.BagOwner()
        self.addCleanup(owner.doCleanups);owner.setUp();self.f=owner
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        p=pathlib.Path(self.temp.name);src=p/'guard.c';lib=p/'guard.so'
        src.write_text('#include "xgba_pc_joint_guard.h"\n'
                       'bool guard(unsigned p,const uint8_t*a,const uint8_t*b,size_t n){return xgba_pc_joint_guard(p,a,b,n);}\n')
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Wno-unused-function','-Werror','-shared','-fPIC','-I',str(ROOT/'integration/mgba'),str(src),'-o',str(lib)],check=True)
        self.native=ctypes.CDLL(str(lib));self.native.guard.argtypes=[ctypes.c_uint,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];self.native.guard.restype=ctypes.c_bool
        self.production=None
        if os.environ.get('XGBA_JOINT_GUARD_LIBRARY'):
            self.production=ctypes.CDLL(os.environ['XGBA_JOINT_GUARD_LIBRARY']).xgba_resident_pc_joint_projection
            self.production.argtypes=self.native.guard.argtypes;self.production.restype=ctypes.c_bool
    def guard(self,p,b,a):
        result=self.native.guard(p,b,a,len(b))
        if self.production is not None:self.assertEqual(self.production(p,b,a,len(b)),result)
        return result
    def trip(self):
        f=self.f;src=FrozenPeer(f.snapshot(RR,f.flashes[RR]));dst=FrozenPeer(f.snapshot(GG,f.flashes[GG]))
        before=dst.raw;source=src.raw
        s,b,h=f.p.travel_joint(GG,110,f.h,src,dst,projection_guard=lambda w,a,b:self.guard(2 if w==GG else 1,a,b))
        self.assertEqual(src.raw,source)
        return src,dst,before,h
    def test_both_directions_accept_actual_owner_candidates(self):
        f=self.f;src,dst,old,h=self.trip()
        self.assertTrue(self.guard(2,old,dst.raw))
        # Native-shaped ordinary Save consumes seven; returned RR mirror
        # updates its real bag, party and paged PC aliases in a second plan.
        fs=f.p.recover_joint()[1];new=bag_flash(GG,fs[GG],3,1,gen=2);raw=f.snapshot(GG,new)
        fp=prepare_save(f.p,Event(SAVE_READY,3,2,8,0,0),raw,h)
        h=f.p.view(GG).publish(fp.next_store,new,expected_sha=h,bag_snapshot=raw)
        dst.raw=raw;old_rr=src.raw
        f.p.travel_joint(RR,110,h,dst,src,projection_guard=lambda w,a,b:self.guard(2 if w==GG else 1,a,b))
        self.assertTrue(self.guard(1,old_rr,src.raw))
        self.assertFalse(self.guard(2,old_rr,src.raw))
    def test_native_refusal_precedes_any_mutation(self):
        f=self.f;src=FrozenPeer(f.snapshot(RR,f.flashes[RR]));dst=FrozenPeer(f.snapshot(GG,f.flashes[GG]))
        before=(src.raw,dst.raw);receipt=f.p.recover_joint()
        def refuse(w,a,b):
            self.assertEqual(w,GG);self.assertEqual(a,before[1])
            self.assertTrue(self.guard(2,a,b))
            altered=bytearray(b);altered[0x100]^=1
            return self.guard(2,a,bytes(altered))
        with self.assertRaisesRegex(ValueError,'native joint destination projection refused'):
            f.p.travel_joint(GG,110,f.h,src,dst,projection_guard=refuse)
        self.assertEqual((src.raw,dst.raw),before)
        self.assertEqual((src.writes,dst.writes),(0,0))
        self.assertEqual(f.p.recover_joint(),receipt)
    def test_tamper_and_unrelated_bytes_are_refused(self):
        f=self.f;src,dst,old,h=self.trip();good=dst.raw
        self.assertTrue(self.guard(2,old,good))
        for at in [0x0100,0x370b8,RAM+0x30f0,RAM+0x5010,RAM+IWRAM+0x18000,len(good)-1,SB-BASE+0x430]:
            bad=bytearray(good);bad[at]^=1
            self.assertFalse(self.guard(2,old,bytes(bad)),hex(at))
        self.assertFalse(self.guard(3,old,good))
        self.assertFalse(self.native.guard(2,old,good,len(old)-1))
        # Coherent CRC plus RAM change to a local key is still out of scope.
        import xgba_tardis_ghost_bag as gb
        bad=bytearray(good);start=RAM+IWRAM;flash=bytearray(good[start:start+FLASH])
        _,sects=gb.checked_sections(flash,gb.FR_LAYOUT);at=sects[1]+0x3b8
        flash[at]^=1;put16(flash,sects[1]+0xff6,checksum(flash[sects[1]:sects[1]+gb.FR_LAYOUT[1][1]]))
        bad[start:start+FLASH]=flash;bad[SB-BASE+0x3b8]^=1
        self.assertFalse(self.guard(2,old,bytes(bad)))

if __name__=='__main__':unittest.main()
