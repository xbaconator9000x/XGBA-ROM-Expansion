"""Exact native RR 58-byte boxed Spiritle receipt and primary deposit only."""
import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_xgba_primary_ghost_ball_toss import recover_r156
from xgba_primary_rr_spiritle_boxed import *

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R156_PROOF','XGBA_R157_PROOF','XGBA_R158_PROOF','XGBA_R160_PROOF','XGBA_R162_PROOF')),'exact private native receipts required')
class NativeRrBoxedSpiritle(unittest.TestCase):
    def test_native_deposit_and_isolated_withdraw(self):
        r=Path(os.environ['XGBA_R158_PROOF']);b=Path(os.environ['XGBA_R160_PROOF']);d=Path(os.environ['XGBA_R162_PROOF']);get=lambda p:(r/p).read_bytes();take=lambda p:(b/p).read_bytes()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'owner.json';o=PrimaryGhostBallToss.from_previous(recover_r156(p,Path(os.environ['XGBA_R156_PROOF'])));p.write_bytes((Path(os.environ['XGBA_R157_PROOF'])/'owner68.json').read_bytes());n=PrimaryGhostHnsNineBallReturn.from_native(o,get('isolated-cold.bin'),get('isolated-cold2.bin'),get('portal-stable.bin'));p.write_bytes(get('final-owner.json'));buy=PrimaryHnsPotionPurchase.from_native_purchase(n,take('buy-cold.bin'));p.write_bytes(take('purchase-owner.json'));x=PrimaryHnsRrPotionTransfer.from_portal(buy,take('return-stable.bin'));p.write_bytes(take('rr-arrival-owner.json'));y=PrimaryRrImportedPotionUse.from_use(x,take('live/rr-stable2.bin'));p.write_bytes(take('rr-final-owner.json'));s75,f75,_,bag75=y.recover_joint()
            dep=tuple((d/(k+'.bin')).read_bytes() for k in ('start','deposit-live','dep-partial','dep-saved','dep-stable','dep-cold'));wd=tuple((d/(k+'.bin')).read_bytes() for k in ('withdrawal-live','wd-partial','wd-saved','wd-stable','wd-cold'));old=p.read_bytes()
            with self.assertRaises(ValueError):PrimaryRrSpiritleBoxed.from_review(y,dep,(*wd[:-1],bytes(len(wd[-1]))))
            z=PrimaryRrSpiritleBoxed.from_review(y,dep,wd);self.assertEqual(p.read_bytes(),old);self.assertEqual(z.spiritile.revision(6).canonical,y.spiritile.revision(6).canonical)
            with self.assertRaises(ValueError):encode_reviewed_rr_spiritle_box(y.starter.revision(11).view(RR).parties[0])
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):z.ordinary_rr_deposit(y,dep,wd)
            self.assertEqual(p.read_bytes(),old)
            self.assertEqual(z.ordinary_rr_deposit(y,dep,wd),'44bfec55716404234eae2964b3b0a1c1fd081f493f7fa7210803895fec8896a2');s76,f76,_,bag76=z.recover_joint();self.assertEqual((s76.generation,s76.active,bag76.shared,bag76.buckets),(76,RR,ONE_POTION,bag75.buckets));self.assertEqual((f76[HNS],f76[GG]),(f75[HNS],f75[GG]));sp=next(e for e in s76.entries if e.identity==SPIRITILE_UID);self.assertEqual((sp.position,sp.revision,unpack_record(sp.canonical)[2]['A'][8]),(Logical('box',0),6,31))
            with self.assertRaises(ValueError):z.ordinary_rr_deposit(y,dep,wd)
            print('Native RR 58-byte deposit and independent withdraw passed; PP31 canonical while boxed',flush=True)
if __name__=='__main__':unittest.main()
