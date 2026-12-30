"""Exact actual native isolated R158 codec receipts; no primary mutation."""
import os,tempfile,unittest
from pathlib import Path
from test_xgba_primary_ghost_ball_toss import recover_r156
from xgba_primary_hns_healed_spiritle_review import *

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R156_PROOF','XGBA_R157_PROOF','XGBA_R158_PROOF')),'exact private native receipts required')
class IsolatedReview(unittest.TestCase):
    def test_actual_native_readback(self):
        d=Path(os.environ['XGBA_R158_PROOF']);prior=Path(os.environ['XGBA_R157_PROOF'])
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'owner.json';old=recover_r156(path,Path(os.environ['XGBA_R156_PROOF']));o=PrimaryGhostBallToss.from_previous(old)
            path.write_bytes((prior/'owner68.json').read_bytes());original=path.read_bytes()
            bad,cold=((d/n).read_bytes() for n in ('isolated-cold.bin','isolated-cold2.bin'))
            with self.assertRaises(ValueError):verify_diagnostic(o,bad,bytes(len(cold)))
            bindings=verify_diagnostic(o,bad,cold)
            self.assertEqual(path.read_bytes(),original);self.assertEqual(o.recover_joint()[2],GEN68)
            self.assertEqual(bindings[-1].revision(5).canonical,o.spiritile.revision(5).canonical)
            self.assertNotIn(HNS,[v.world for v in o.spiritile.revision(5).views])
            print('Actual isolated H&S party/PC readback passed; immutable primary gen68',flush=True)
if __name__=='__main__':unittest.main()
