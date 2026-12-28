"""Independent C guard and replay of exact privately retained native evidence."""
import ctypes,os,subprocess,tempfile,unittest
from pathlib import Path
from xgba_hns_first_visit_rr import *
import test_xgba_three_resident_prepared as prepared
from xgba_shared_pc_ledger import digest

class Guard(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);p=Path(t.name)/'guard.so'
        subprocess.run(['cc','-shared','-fPIC','-O2',str(Path(__file__).with_name('xgba_hns_joint_guard_probe.c')),'-o',str(p)],check=True)
        self.lib=ctypes.CDLL(str(p));self.lib.check_joint.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];self.lib.check_joint.restype=ctypes.c_bool
        self.lib.check_trainer.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t,ctypes.c_char_p];self.lib.check_trainer.restype=ctypes.c_bool
        self.lib.check_lineage.restype=ctypes.c_bool
    def test_three_world_lineage(self):self.assertTrue(self.lib.check_lineage())
    @unittest.skipUnless(os.getenv('XGBA_R131_LIVE'),'private native frozen target required')
    def test_actual_combined_guard_and_mutations(self):
        p=Path(os.environ['XGBA_R131_LIVE'])
        a=(p/'hns-frozen.bin').read_bytes();b=(p/'hns-staged.bin').read_bytes()
        self.assertTrue(self.lib.check_joint(a,b,len(a)))
        sb2=struct.unpack_from('<I',a,RAM+0x41d4)[0]-0x02000000
        trainer=a[sb2:sb2+14]
        self.assertTrue(self.lib.check_trainer(a,b,len(a),trainer))
        self.assertFalse(self.lib.check_trainer(a,b,len(a),bytes(14)))
        for off in (0x1780,sb2,0x342a4,0x34764,RAM+0x41dc,RAM+IWRAM+7,len(a)-1):
            q=bytearray(b);q[off]^=1
            with self.subTest(off=off):self.assertFalse(self.lib.check_joint(a,bytes(q),len(a)))

@unittest.skipUnless(os.getenv('XGBA_R131_LIVE') and os.getenv('XGBA_R130_ROOT') and os.getenv('XGBA_R128_INPUTS') and os.getenv('XGBA_R128_PAIR') and os.getenv('XGBA_R128_OWNER'),'exact private native evidence')
class ScopedNative(unittest.TestCase):
    def test_verified_same_player_first_visit_and_final_owner(self):
        f=prepared.PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        seed,info=provision(f.owner,f.extended)
        self.assertEqual(digest(seed),SEED)
        old=f.owner.recover_joint();t=capture(RR,f.owner.carts[RR].original,old[1][RR]).player
        with self.assertRaises(ValueError):verify_same(t,capture(GG,f.owner.carts[GG].original,old[1][GG]))
        p=Path(os.environ['XGBA_R131_LIVE'])
        # Reopen the actual final native owner, on an independent private copy.
        path=f.path.with_name('native-final.json');path.write_bytes((p/'final-owner.private.json').read_bytes());path.chmod(0o600)
        final=ScopedOwner(path,f.extended,tuple(f.owner.carts.values()),t)
        report=verify_cold(final,(p/'cold/cold.bin').read_bytes())
        self.assertEqual(report['owner'],'38ec58d1633b387605de6ffc47b5e1233f6395b9334fd75cacd19b2e87613304')
        self.assertEqual(report['flash'],'01fa9cb407cdf89b886835e3d04ca19d72c0e6a306315f8c541f2fec7de5abbf')
        self.assertEqual(report['snapshot'],'09ef842672dda0f548d7fc64c337b951724b2fe4f524f1e03b7e2c806e82340d')
        self.assertEqual((p/'gg-before.bin').read_bytes(),(p/'gg-after.bin').read_bytes())
        self.assertEqual(flash((p/'rr-request.bin').read_bytes()),flash((p/'rr-after.bin').read_bytes()))
        self.assertEqual(f.owner.recover_joint(),old)
        self.assertEqual(f.prior.read_bytes(),f.original)

if __name__=='__main__':unittest.main()
