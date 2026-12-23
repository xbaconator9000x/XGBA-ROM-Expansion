import os,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_tardis_mixed_live_transaction import *
from xgba_tardis_hoenn_roster import met_location

class LiveMixedTests(unittest.TestCase):
    def test_refuse_unreviewed_source(self):
        with self.assertRaises(ValueError):stage(b"wrong",b"wrong")
    def test_exact_native_witness(self):
        env={k:os.getenv("XGBA_LIVE_"+k) for k in ("HNS","EE","NATIVE")}
        if not all(env.values()):self.skipTest("requires the exact private native fixtures")
        hs,ee,ns=(Path(env[k]).read_bytes() for k in ("HNS","EE","NATIVE"))
        staged=stage(hs,ee);result=reverse(hs,staged,ns,hs,ns)
        self.assertEqual(digest(result),"248269ec3c1a0f673ac0d1e8b66779d09e2d84290b36858b5effd8a4cd72bb31")
        original=read_roster(hs,"hns");after=read_roster(result,"hns")
        self.assertEqual(after,Roster((original.party[1],original.party[0],original.party[2]),original.boxes))
        self.assertEqual({met_location(m) for m in after.party},{63})
        for args in [(hs,staged,staged,hs,staged),(hs,staged,ns,b"wrong",ns),(hs,staged,ns,hs,b"wrong")]:
            with self.subTest(args_lengths=tuple(map(len,args))),self.assertRaises(ValueError):reverse(*args)
        old=read_roster(ns,"ee");tampered=write_roster(ns,"ee",old,Roster((old.party[1],old.party[0],old.party[2]),old.boxes))
        with self.assertRaises(ValueError):reverse(hs,staged,tampered,hs,tampered)
    def test_no_current_on_failed_native_probe(self):
        env={k:os.getenv("XGBA_LIVE_"+k) for k in ("HNS","EE","HNS_ROM","EE_ROM")}
        if not all(env.values()):self.skipTest("requires private exact local fixtures")
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/"failure"
            a=SimpleNamespace(hns_save=Path(env["HNS"]),ee_save=Path(env["EE"]),hns_rom=Path(env["HNS_ROM"]),ee_rom=Path(env["EE_ROM"]),probe=Path("/bin/true"),core=Path("/nonexistent"),output=out)
            with self.assertRaises(ValueError):publish(a)
            self.assertFalse((out/"CURRENT").exists())
if __name__=="__main__":unittest.main()
