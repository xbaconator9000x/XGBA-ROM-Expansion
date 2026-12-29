"""R155 native portal evidence test; full owner publication is opt-in."""
import os,gzip,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_primary_ghost_boxed_transfer import *
@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R128_PAIR','XGBA_R130_ROOT','XGBA_R153_LIVE','XGBA_R155_PROOF')),'exact private receipts required')
class NativeBoxedPortal(unittest.TestCase):
    def test_readonly_native_portal(self):
        b=Path(os.environ['XGBA_R130_ROOT']);p=Path(os.environ['XGBA_R128_PAIR'])
        rom=(p/'Pokémon Heart and Soul (v2.0.6).gba').read_bytes();prepared=(b/'r129-prepared-portal.private.gba').read_bytes()
        before=gzip.decompress((Path(os.environ['XGBA_R153_LIVE'])/'deposit-cold.bin.gz').read_bytes())
        proof=Path(os.environ['XGBA_R155_PROOF']);saved,stable=(gzip.decompress((proof/(n+'.bin.gz')).read_bytes()) for n in ('portal-save','portal-stable'))
        n=verify_native_portal(rom,prepared,before,saved,stable)
        self.assertEqual(n.generation,22)
        self.assertEqual([i for i,_ in n.boxed],[0,1])
        with self.assertRaises(ValueError):verify_native_portal(rom,prepared,before,saved,bytes(len(stable)))
    @unittest.skipUnless(os.getenv('XGBA_R155_FULL_OWNER_TEST')=='1','requires memory-capable full primary owner fixture')
    def test_atomic_primary_portal(self):
        from tempfile import TemporaryDirectory
        from xgba_primary_ghost_boxed_fixture import load_fixture
        with TemporaryDirectory() as d:
            path=Path(d)/'owner.json';f,old,new,before,saved,stable,proof=load_fixture(path)
            try:
                original=path.read_bytes()
                with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                    with self.assertRaises(OSError):new.ordinary_portal(old,before,saved,stable,proof)
                self.assertEqual(path.read_bytes(),original)
                sha=new.ordinary_portal(old,before,saved,stable,proof)
                s,fl,actual,bag=new.recover_joint()
                self.assertEqual((sha,actual,s.active,s.generation),(actual,actual,HNS,65))
                self.assertEqual(next(e.position for e in s.entries if e.identity==SPIRITILE_UID),Logical('box',0))
                self.assertEqual(u16(next(e.canonical for e in s.entries if e.identity==SPIRITILE_UID),86),14)
            finally:f.doCleanups()
if __name__=='__main__':unittest.main()
