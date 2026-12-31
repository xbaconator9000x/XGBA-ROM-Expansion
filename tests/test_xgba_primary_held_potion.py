"""R173 actual held custody across the resident phonebox, native Take and cold.
The optional archived receipts are owner-authorized; no raw assets in the repo.
"""
import gzip,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_recover_gen79_registry import recover,GEN79
from xgba_primary_held_potion import *

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R173_ROOT','XGBA_GEN79_HISTORY','XGBA_GEN79_OWNER')),'exact owner-private history and native receipts required')
class HeldPotion(unittest.TestCase):
    def test_actual_give_resident_transfer_take_cold(self):
        r=Path(os.environ['XGBA_R173_ROOT']);d=r/'live2';l=r/'resume';owner=Path(os.environ['XGBA_GEN79_OWNER'])
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'owner.json';q,_=recover(path,Path(os.environ['XGBA_GEN79_HISTORY']),owner);orig=path.read_bytes();self.assertEqual(digest(orig),GEN79)
            rs=tuple((d/(k+'.bin')).read_bytes() for k in ('hns-cold','give-live','field-after-give','portal-field','saved','stable'))
            with self.assertRaises(ValueError):PrimaryHeldPotion.from_native(q,(*rs[:-1],bytes(len(rs[-1]))))
            self.assertEqual(path.read_bytes(),orig)
            a,sha=PrimaryHeldPotion.from_native(q,rs);self.assertEqual(sha,'76f2293622f73894de23359ac024a41ee24329ee2fddb07a60824d6812d44672');s,f,_,b=a.recover_joint();self.assertEqual((s.generation,s.active,b.shared),(80,HNS,BALLS_NINE))
            with self.assertRaises(ValueError):a.travel_portal(None,None,None)
            raw={k:(l/(k+'.bin')).read_bytes() for k in ('hns-request','rr-frozen','gg-frozen','rr-boarded','gg-before')};oam=tuple((l/('hns-boarded.'+k)).read_bytes() for k in ('oam','vram'));iso=(r/'radical-red-held-cold.bin').read_bytes();staged=(l/'rr-staged.bin').read_bytes();old=path.read_bytes()
            with self.assertRaises(ValueError):a.publish_rr(raw,oam,iso,bytes(len(staged)))
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):a.publish_rr(raw,oam,iso,staged)
            self.assertEqual(path.read_bytes(),old);self.assertEqual(a.publish_rr(raw,oam,iso,staged),GEN81);s,f,_,b=a.recover_joint();self.assertEqual((s.generation,s.active,b.shared),(81,RR,BALLS_NINE));self.assertEqual(a.identity['held_custody']['qty'],1)
            vals=tuple((l/(k+'.bin')).read_bytes() for k in ('rr-arrival','rr-taken-live','rr-bag-one2'));partial=tuple((l/(k+'.bin')).read_bytes() for k in ('rr-stable','rr-partial4'));stable=(l/'rr-complete2.bin').read_bytes();cold=(r/'rr-final-cold.bin').read_bytes();peers=tuple((l/(k+'.bin')).read_bytes() for k in ('hns-departure','hns-after','gg-after'));old=path.read_bytes()
            with self.assertRaises(ValueError):PrimaryReturnedPotion.from_take(a,*vals,partial,stable,bytes(len(cold)),peers)
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):PrimaryReturnedPotion.from_take(a,*vals,partial,stable,cold,peers)
            self.assertEqual(path.read_bytes(),old);q,sha=PrimaryReturnedPotion.from_take(a,*vals,partial,stable,cold,peers);self.assertEqual(sha,'a3487099aa0b44d9aa0a15c9f7aed4ad326cf857c16d2e0fbc1568e401561c82');n,f2,_,b2=q.recover_joint();self.assertEqual((n.generation,n.active,b2.shared),(82,RR,ONE_POTION));self.assertEqual((f2[HNS],f2[GG],b2.buckets),(f[HNS],f[GG],b.buckets));self.assertEqual(q.identity['held_custody']['status'],'returned-to-bag')
            with self.assertRaises(ValueError):PrimaryReturnedPotion.from_take(a,*vals,partial,stable,cold,peers)
            self.assertEqual(digest(gzip.decompress(owner.read_bytes())),GEN79)

if __name__=='__main__':unittest.main()
