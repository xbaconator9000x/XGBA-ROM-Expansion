"""R160 actual native Cherrygrove purchase with private native receipts."""
import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_xgba_primary_ghost_ball_toss import recover_r156
from xgba_primary_hns_potion_purchase import *

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R156_PROOF','XGBA_R157_PROOF','XGBA_R158_PROOF','XGBA_R160_PROOF')),'exact private native receipts required')
class NativePurchase(unittest.TestCase):
    def test_purchase_and_damage(self):
        r=Path(os.environ['XGBA_R158_PROOF']);d=Path(os.environ['XGBA_R160_PROOF']);get=lambda p:(r/p).read_bytes()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'owner.json';o=PrimaryGhostBallToss.from_previous(recover_r156(p,Path(os.environ['XGBA_R156_PROOF'])));p.write_bytes((Path(os.environ['XGBA_R157_PROOF'])/'owner68.json').read_bytes())
            n=PrimaryGhostHnsNineBallReturn.from_native(o,get('isolated-cold.bin'),get('isolated-cold2.bin'),get('portal-stable.bin'));p.write_bytes(get('final-owner.json'));s,fl,sha,bag=n.recover_joint();origin=p.read_bytes()
            new=PrimaryHnsPotionPurchase.from_native_purchase(n,(d/'buy-cold.bin').read_bytes())
            args=(get('live/hns-cold-final.bin'),*((d/(k+'.bin')).read_bytes() for k in ('purchase-field-final','buy-partial','buy-saved','buy-stable','buy-cold')))
            with self.assertRaises(ValueError):new.ordinary_purchase(n,*args[:-1],bytes(len(args[-1])))
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):new.ordinary_purchase(n,*args)
            self.assertEqual(p.read_bytes(),origin)
            self.assertEqual(new.ordinary_purchase(n,*args),'59e676ce4361e706d5f22574be820167910d955c7304d5d44d991fb5b0e9ac5b');s2,fl2,_,bag2=new.recover_joint();self.assertEqual((s2.generation,s2.active,bag2.shared,bag2.buckets),(72,HNS,TWO_POTIONS,bag.buckets));self.assertEqual((fl2[GG],fl2[RR]),(fl[GG],fl[RR]))
            with self.assertRaises(ValueError):new.ordinary_purchase(n,*args)
            print('Actual Cherrygrove native purchase 2 Potions, -400 money, HP16 Chikorita, native cold verified',flush=True)
if __name__=='__main__':unittest.main()
