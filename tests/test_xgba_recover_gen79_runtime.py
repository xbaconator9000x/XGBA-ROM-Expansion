import gzip,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_recover_gen79_runtime import owner,checked,CARTS,build,cold

class Recovery(unittest.TestCase):
    def test_bad_owner_and_input_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad';p.write_bytes(gzip.compress(b'{}'))
            with self.assertRaisesRegex(ValueError,'not exact Gen79'):owner(p)
            with self.assertRaisesRegex(ValueError,'exact input mismatch'):checked(p,CARTS['heart-soul'][0])
    @unittest.skipUnless(os.environ.get('XGBA_GEN79_OWNER'),'authorized owner fixture optional')
    def test_owner_guard(self):
        p=owner(os.environ['XGBA_GEN79_OWNER']);self.assertEqual(p['store']['payload']['generation'],79)
        self.assertEqual(p['carts'],CARTS)
    @unittest.skipUnless(os.environ.get('XGBA_GEN79_RUNTIME'),'authorized native fixtures optional')
    def test_independent_native_cold(self):
        paths={k:os.environ['XGBA_GEN79_'+name] for k,name in zip(CARTS,('HNS','GG','RR'))}
        with tempfile.TemporaryDirectory() as d:
            r=cold(os.environ['XGBA_GEN79_OWNER'],os.environ['XGBA_GEN79_CORE'],paths,os.environ['XGBA_GEN79_RUNTIME'],Path(d)/'proof')
            self.assertEqual([r[k]['native_generation'] for k in CARTS],[26,9,21])
            self.assertEqual([r[k]['party_count'] for k in CARTS],[3,3,2])
            self.assertTrue(all(v['cold_flash_exact'] for v in r.values()))

if __name__=='__main__':unittest.main()
