"""Actual prior R160 purchase → reviewed RR → real imported use/Save/cold."""
import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_xgba_primary_ghost_ball_toss import recover_r156
from xgba_primary_rr_imported_potion_use import *

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R156_PROOF','XGBA_R157_PROOF','XGBA_R158_PROOF','XGBA_R160_PROOF')),'exact private native receipts required')
class NativeImportedPotion(unittest.TestCase):
    def test_actual_native_imported_potion_use(self):
        r=Path(os.environ['XGBA_R158_PROOF']);d=Path(os.environ['XGBA_R160_PROOF']);l=d/'live';get=lambda p:(r/p).read_bytes()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'owner.json';o=PrimaryGhostBallToss.from_previous(recover_r156(p,Path(os.environ['XGBA_R156_PROOF'])));p.write_bytes((Path(os.environ['XGBA_R157_PROOF'])/'owner68.json').read_bytes())
            n=PrimaryGhostHnsNineBallReturn.from_native(o,get('isolated-cold.bin'),get('isolated-cold2.bin'),get('portal-stable.bin'));p.write_bytes(get('final-owner.json'));buy=PrimaryHnsPotionPurchase.from_native_purchase(n,(d/'buy-cold.bin').read_bytes());p.write_bytes((d/'purchase-owner.json').read_bytes());s72,f72,_,bag72=buy.recover_joint()
            args=tuple((d/(k+'.bin')).read_bytes() for k in ('return-partial','return-saved','return-stable'));x=PrimaryHnsRrPotionTransfer.from_portal(buy,args[-1]);cold=(d/'rr-isolated-cold.bin').read_bytes();old=p.read_bytes()
            with self.assertRaises(ValueError):x.ordinary_hns_portal(buy,*args,bytes(len(cold)))
            self.assertEqual(p.read_bytes(),old)
            self.assertEqual(x.ordinary_hns_portal(buy,*args,cold),'6fd2725ab7a2231fb4df1ffbda821fd96aa57ee5f91fb4674eff4332beff06b4');s73,f73,_,bag73=x.recover_joint();self.assertEqual((f73[RR],f73[GG],bag73.shared,bag73.buckets),(f72[RR],f72[GG],TWO_POTIONS,bag72.buckets))
            raw={k:(l/(k+'.bin')).read_bytes() for k in ('hns-request','rr-frozen','rr-boarded','gg-frozen','gg-before')};oam=tuple((l/('hns-boarded.'+a)).read_bytes() for a in ('oam','vram'));staged=(l/'rr-staged.bin').read_bytes();old=p.read_bytes()
            with self.assertRaises(ValueError):x.publish_rr_potion(raw,oam,bytes(len(staged)))
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):x.publish_rr_potion(raw,oam,staged)
            self.assertEqual(p.read_bytes(),old)
            self.assertEqual(x.publish_rr_potion(raw,oam,staged),ARRIVAL_OWNER);s74,f74,_,bag74=x.recover_joint();self.assertEqual((f74[HNS],f74[GG],bag74.shared,bag74.buckets),(f73[HNS],f73[GG],TWO_POTIONS,bag72.buckets))
            y=PrimaryRrImportedPotionUse.from_use(x,(l/'rr-stable2.bin').read_bytes());a=tuple((l/(k+'.bin')).read_bytes() for k in ('rr-arrival','rr-potion-heal-live','rr-used-field'));partials=tuple((l/(k+'.bin')).read_bytes() for k in ('rr-partial','rr-saved','rr-stable'));args=(*a,partials,(l/'rr-saved2.bin').read_bytes(),(l/'rr-stable2.bin').read_bytes());old=p.read_bytes()
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):y.ordinary_rr_use(x,*args)
            self.assertEqual(p.read_bytes(),old)
            self.assertEqual(y.ordinary_rr_use(x,*args),'27d305bc7db834fb353eb7940b3edb21e105addd3e6c5db4a7b8254a1742b3b8');s75,f75,_,bag75=y.recover_joint();self.assertEqual((s75.generation,s75.active,bag75.shared,bag75.buckets),(75,RR,ONE_POTION,bag72.buckets));self.assertEqual((f75[HNS],f75[GG]),(f73[HNS],f73[GG]))
            self.assertEqual(y.verify_cold_rr((l/'rr-final-cold.bin').read_bytes())['native_generation'],19)
            with self.assertRaises(ValueError):y.ordinary_rr_use(x,*args)
            print('Actual imported Potion restored Chikorita HP16→19, stack2→1, nine balls + separate cash/keys, cold exact',flush=True)
if __name__=='__main__':unittest.main()
