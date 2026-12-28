"""Optional exact native R130 acceptance fixture."""
import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from xgba_three_resident_prepared import *
import test_xgba_hns_owner_bindings as owner_views
from xgba_hns_owner_bindings import verify_native_pc_cycle

@unittest.skipUnless(os.getenv('XGBA_R130_ROOT') and os.getenv('XGBA_R128_INPUTS') and os.getenv('XGBA_R128_PAIR') and os.getenv('XGBA_R128_OWNER'),'exact private native receipts')
class PreparedThree(unittest.TestCase):
    def setUp(self):
        fixture=owner_views.NativeOwnerViews();fixture.setUp()
        self.extended=verify_native_pc_cycle(fixture.rom,fixture.bs,fixture.cards,*fixture.receipts)
        self.bs=fixture.bs
        p=Path(os.environ['XGBA_R130_ROOT']);q=Path(os.environ['XGBA_R128_PAIR'])
        self.prior=Path(os.environ['XGBA_R128_OWNER'])
        self.original=self.prior.read_bytes()
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.path=Path(tmp.name)/'owner.json'
        self.path.write_bytes(self.original);self.path.chmod(0o600)
        h=(q/'Pokémon Heart and Soul (v2.0.6).gba').read_bytes()
        paired=tuple(Cart(w,(q/n).read_bytes(),(p/'pair2'/s).read_bytes()) for w,n,s in ((RR,'rr-original.gba','rr-selector.gba'),(GG,'ghost-original.gba','gg-selector.gba')))
        self.legacy=MultiOwner(self.path,self.bs,(*paired,Cart(HNS,h,h)),shared_bag=True,allow_dormant_hns=True)
        self.owner=PreparedDormantOwner(self.path,self.bs,(*paired,Cart(HNS,h,(p/'r129-prepared-portal.private.gba').read_bytes())))
        self.s=(p/'r130-hns-save/saved.bin').read_bytes(); self.stable=(p/'r130-hns-save/stable.bin').read_bytes()
        live=p/'r130-three-live'
        self.raw={k:(live/(k+'.bin')).read_bytes() for k in (*SNAP_PINS,'gg-frozen','hns-frozen')}
        self.oam={k:tuple((live/(k+'.'+ext)).read_bytes() for ext in ('oam','vram')) for k in ('hns-cold','hns-boarded')}
    def test_actual_migration_and_refusals(self):
        s,f,h,b=self.legacy.recover_joint()
        with self.assertRaises(ValueError):self.owner.migrate(self.legacy,'stale',self.s,self.stable,self.raw,self.oam)
        corrupt=dict(self.raw);corrupt['gg-frozen']=bytes(SIZE)
        with self.assertRaises(ValueError):self.owner.migrate(self.legacy,h,self.s,self.stable,corrupt,self.oam)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before rename')):
            with self.assertRaises(OSError):self.owner.migrate(self.legacy,h,self.s,self.stable,self.raw,self.oam)
        self.assertEqual(self.path.read_bytes(),self.original)
        receipt=self.owner.migrate(self.legacy,h,self.s,self.stable,self.raw,self.oam)
        st,fl,sha,bag=self.owner.recover_joint()
        self.assertEqual((st.active,st.generation,st.entries,sha),(s.active,s.generation,s.entries,receipt))
        self.assertEqual((fl[RR],fl[GG],digest(fl[HNS])),(f[RR],f[GG],SAVE))
        self.assertEqual(dict(bag.buckets)[HNS],LOCAL)
        self.assertEqual(self.prior.read_bytes(),self.original)
        report=preflight(self.owner,self.extended,self.raw,self.oam)
        self.assertTrue(report['active_unchanged']);self.assertNotEqual(report['source_trainer'],report['target_trainer'])
        print('actual frozen H&S preflight',report)
        with self.assertRaises(ValueError):self.legacy.recover_joint()
        with self.assertRaises(ValueError):self.owner.view(HNS)
        with self.assertRaises(ValueError):self.owner._stage(st,fl,HNS,0)
        if os.getenv('XGBA_R130_PRIVATE_OUTPUT'):
            out=Path(os.environ['XGBA_R130_PRIVATE_OUTPUT']);out.write_bytes(self.path.read_bytes());out.chmod(0o600)
            print('prepared dormant owner',receipt)
if __name__=='__main__':unittest.main()
