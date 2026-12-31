"""Actual H&S harvest/Give, resident RR transfer, battle heal and cold.
Owner-private native receipts are optional, never committed to source.
"""
import gzip,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_recover_gen79_registry import recover
from xgba_primary_held_oran import *

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R174_ROOT','XGBA_GEN79_HISTORY','XGBA_GEN79_OWNER')),'exact owner-private receipts required')
class HeldOran(unittest.TestCase):
    def test_native_full_held_lifecycle(self):
        r=Path(os.environ['XGBA_R174_ROOT']);d=r/'live';owner=Path(os.environ['XGBA_GEN79_OWNER'])
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'owner.json';q,_=recover(path,Path(os.environ['XGBA_GEN79_HISTORY']),owner);original=path.read_bytes();self.assertEqual(digest(original),GEN79)
            vals=tuple((d/(k+'.bin')).read_bytes() for k in ('hns-cold','tree-before','tree-dialogue','berries-before-give','berry-gave','portal-field','partial','stable'))
            with self.assertRaises(ValueError):PrimaryHeldOran.from_native(q,(*vals[:-1],bytes(len(vals[-1]))))
            self.assertEqual(path.read_bytes(),original);a,sha=PrimaryHeldOran.from_native(q,vals);self.assertEqual(sha,'155e91b26257eddf972153787bf08060f6075208ec47afcd8cb2b493738b98c6')
            raw={k:(d/(k+'.bin')).read_bytes() for k in ('hns-request','rr-frozen','gg-frozen','rr-boarded','gg-before')};oam=tuple((d/('hns-boarded.'+k)).read_bytes() for k in ('oam','vram'));iso=(r/'radical-red-oran-cold.bin').read_bytes();stage=(d/'rr-staged.bin').read_bytes()
            old=path.read_bytes()
            with self.assertRaises(ValueError):a.publish_rr(raw,oam,iso,bytes(len(stage)))
            self.assertEqual(path.read_bytes(),old);self.assertEqual(a.publish_rr(raw,oam,iso,stage),GEN81)
            s,f,_,b=a.recover_joint();receipts=tuple((d/(k+'.bin')).read_bytes() for k in ('rr-arrival','rr-turn10-d','rr-turn10-i','rr-turn10-j','rr-complete'))+((r/'rr-final-cold.bin').read_bytes(),);partials=tuple((d/f'rr-save-partial{i}.bin').read_bytes() for i in (1,2,3));peers=tuple((d/(k+'.bin')).read_bytes() for k in ('hns-after','gg-after'));old=path.read_bytes()
            with self.assertRaises(ValueError):PrimaryConsumedOran.from_battle(a,(*receipts[:-1],bytes(len(receipts[-1]))),partials,peers)
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):PrimaryConsumedOran.from_battle(a,receipts,partials,peers)
            self.assertEqual(path.read_bytes(),old);z,sha=PrimaryConsumedOran.from_battle(a,receipts,partials,peers);self.assertEqual(sha,'935083a77c36c41793327bfa19ea17a2f5b7f5e7a176379468a49d4bb8dffc20')
            n,f2,_,b2=z.recover_joint();self.assertEqual((n.generation,n.active,b2.shared),(82,RR,ONE_POTION));self.assertEqual((f2[HNS],f2[GG],b2.buckets),(f[HNS],f[GG],b.buckets));self.assertEqual(z.identity['oran_custody']['status'],'consumed-native-heal')
            with self.assertRaises(ValueError):PrimaryConsumedOran.from_battle(a,receipts,partials,peers)
            self.assertEqual(digest(gzip.decompress(owner.read_bytes())),GEN79)

if __name__=='__main__':unittest.main()
