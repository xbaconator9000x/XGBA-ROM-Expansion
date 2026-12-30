"""Exact RR compressed box→H&S native 80-byte box→actual withdrawal/cold."""
import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_xgba_primary_ghost_ball_toss import recover_r156
from xgba_primary_hns_crossworld_spiritle_withdrawal import *

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R156_PROOF','XGBA_R157_PROOF','XGBA_R158_PROOF','XGBA_R160_PROOF','XGBA_R162_PROOF','XGBA_R163_PROOF')),'exact private native receipts required')
class NativeCrossworldBox(unittest.TestCase):
    def test_actual_boxed_crossworld_withdrawal(self):
        r=Path(os.environ['XGBA_R158_PROOF']);b=Path(os.environ['XGBA_R160_PROOF']);d=Path(os.environ['XGBA_R162_PROOF']);v=Path(os.environ['XGBA_R163_PROOF']);l=v/'live';get=lambda p:(r/p).read_bytes();take=lambda p:(b/p).read_bytes()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'owner.json';o=PrimaryGhostBallToss.from_previous(recover_r156(p,Path(os.environ['XGBA_R156_PROOF'])));p.write_bytes((Path(os.environ['XGBA_R157_PROOF'])/'owner68.json').read_bytes());n=PrimaryGhostHnsNineBallReturn.from_native(o,get('isolated-cold.bin'),get('isolated-cold2.bin'),get('portal-stable.bin'));p.write_bytes(get('final-owner.json'));buy=PrimaryHnsPotionPurchase.from_native_purchase(n,take('buy-cold.bin'));p.write_bytes(take('purchase-owner.json'));x=PrimaryHnsRrPotionTransfer.from_portal(buy,take('return-stable.bin'));p.write_bytes(take('rr-arrival-owner.json'));y=PrimaryRrImportedPotionUse.from_use(x,take('live/rr-stable2.bin'));p.write_bytes(take('rr-final-owner.json'));dep=tuple((d/(k+'.bin')).read_bytes() for k in ('start','deposit-live','dep-partial','dep-saved','dep-stable','dep-cold'));wd=tuple((d/(k+'.bin')).read_bytes() for k in ('withdrawal-live','wd-partial','wd-saved','wd-stable','wd-cold'));z=PrimaryRrSpiritleBoxed.from_review(y,dep,wd);p.write_bytes((d/'boxed-owner.json').read_bytes());s76,f76,_,b76=z.recover_joint()
            args=tuple((v/(k+'.bin')).read_bytes() for k in ('portal-partial','portal-saved','portal-stable'));a=PrimaryRrHnsBoxedSpiritle.from_portal(z,args[-1]);cold=(v/'hns-isolated-cold.bin').read_bytes();old=p.read_bytes()
            with self.assertRaises(ValueError):a.ordinary_rr_portal(z,*args,bytes(len(cold)))
            self.assertEqual(p.read_bytes(),old)
            self.assertEqual(a.ordinary_rr_portal(z,*args,cold),'7225c7b90736ecce4243be2e9070f77499a2d191f02348edcb91011c163ebcb8');s77,f77,_,b77=a.recover_joint();self.assertEqual((f77[HNS],f77[GG],b77.shared,b77.buckets),(f76[HNS],f76[GG],ONE_POTION,b76.buckets))
            raw={k:(l/(k+'.bin')).read_bytes() for k in ('rr-request','gg-frozen','gg-before','hns-frozen','hns-boarded')};oam=tuple((l/('hns-boarded.'+k)).read_bytes() for k in ('oam','vram'));staged=(l/'hns-staged.bin').read_bytes();old=p.read_bytes()
            with self.assertRaises(ValueError):a.publish_hns_boxed(raw,oam,bytes(len(staged)))
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):a.publish_hns_boxed(raw,oam,staged)
            self.assertEqual(p.read_bytes(),old)
            self.assertEqual(a.publish_hns_boxed(raw,oam,staged),ARRIVAL_OWNER);s78,f78,_,b78=a.recover_joint();self.assertEqual((f78[RR],f78[GG],b78.shared,b78.buckets),(f77[RR],f77[GG],ONE_POTION,b76.buckets));sp=next(e for e in s78.entries if e.identity==SPIRITILE_UID);self.assertEqual((sp.position,unpack_record(sp.canonical)[2]['A'][8]),(Logical('box',0),31))
            q=PrimaryHnsCrossworldSpiritleWithdrawal.from_withdrawal(a,(l/'stable.bin').read_bytes());args=tuple((l/(k+'.bin')).read_bytes() for k in ('hns-arrival','native-box','native-withdraw-live','native-withdrew-field','save-partial','saved','stable'));old=p.read_bytes()
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):q.ordinary_withdrawal(a,*args)
            self.assertEqual(p.read_bytes(),old)
            self.assertEqual(q.ordinary_withdrawal(a,*args),'ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f');sf,ff,_,bf=q.recover_joint();self.assertEqual((sf.generation,sf.active,bf.shared,bf.buckets),(79,HNS,ONE_POTION,b76.buckets));self.assertEqual((ff[RR],ff[GG]),(f77[RR],f77[GG]));current=next(e for e in sf.entries if e.identity==SPIRITILE_UID);self.assertEqual((current.position,current.canonical,current.revision),(Logical('party',2),sp.canonical,sp.revision));self.assertEqual(q.verify_hns_cold((l/'hns-final-cold.bin').read_bytes())['native_generation'],26)
            with self.assertRaises(ValueError):q.ordinary_withdrawal(a,*args)
            print('Actual native RR boxed→H&S boxed→PC withdrawal preserved PP31, HP19, one Potion/nine balls and cold recovery',flush=True)
if __name__=='__main__':unittest.main()
