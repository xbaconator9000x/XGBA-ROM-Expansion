"""Closed multi-world migration from exact prior owner, not active travel."""
import gzip,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_recover_gen79_registry import recover,GEN79
from xgba_staged_native_registry import *

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_NATIVE_ADMISSION_MANIFEST','XGBA_GEN79_HISTORY','XGBA_GEN79_OWNER')),'exact owner-private native receipts required')
class StagedNativeRegistry(unittest.TestCase):
    def test_six_world_closed_candidate(self):
        manifest=json.loads(Path(os.environ['XGBA_NATIVE_ADMISSION_MANIFEST']).read_text());inputs={w:tuple(Path(f).read_bytes() for f in manifest[w]) for w in ('firered','unbound','odyssey')}
        owner=Path(os.environ['XGBA_GEN79_OWNER']);authority=gzip.decompress(owner.read_bytes())
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)/'base.json';q,_=recover(base,os.environ['XGBA_GEN79_HISTORY'],owner);prior=base.read_bytes()
            z=StagedRegistry(Path(t)/'candidate.json',q,inputs)
            with self.assertRaises(ValueError):z.prepare('wrong')
            with patch('xgba_staged_native_registry.os.link',side_effect=OSError('before exclusive publication')):
                with self.assertRaises(OSError):z.prepare(GEN79)
            self.assertFalse(z.path.exists());self.assertEqual(base.read_bytes(),prior)
            sha=z.prepare(GEN79);self.assertEqual(sha,'7b5f23576e42a63c4b46b5dd9ac2490ffb82d2e6bc73e8247c08c4d202e9a7d9')
            state,flash,bag,local,rev=z.recover();self.assertEqual(sha,rev)
            self.assertEqual((state.active,state.generation,state.boxes,len(flash),len(bag.buckets)),('heart-soul',79,120,6,6))
            self.assertEqual(tuple((w,len(v['local_ids'])) for w,v in sorted(local.items())),(('firered',0),('odyssey',2),('unbound',0)))
            self.assertEqual(dict(bag.buckets)['heart-soul'],(('key',461,1),('key',874,1)))
            self.assertEqual(tuple(flash[w] for w in inputs),tuple(v[2] for v in inputs.values()))
            for op in (z.travel,z.save):
                with self.assertRaises(ValueError):op()
            with self.assertRaises(ValueError):z.prepare(GEN79)
            original=z.path.read_bytes();doc=json.loads(original);doc['payload']['local_custody']['odyssey']['local_ids']=[];doc['sha256']=digest(stable(doc['payload']));z.path.write_bytes(stable(doc)+b'\n')
            with self.assertRaises(ValueError):z.recover()
            z.path.write_bytes(original);self.assertEqual(z.recover()[-1],sha)
            self.assertEqual(base.read_bytes(),prior);self.assertEqual(gzip.decompress(owner.read_bytes()),authority)
    def test_seven_world_closed_candidate(self):
        manifest=json.loads(Path(os.environ['XGBA_NATIVE_ADMISSION_MANIFEST']).read_text())
        if 'emerald' not in manifest:self.skipTest('exact EE receipt unavailable')
        inputs={w:tuple(Path(f).read_bytes() for f in manifest[w]) for w in ('firered','unbound','odyssey','emerald')}
        owner=Path(os.environ['XGBA_GEN79_OWNER']);authority=gzip.decompress(owner.read_bytes())
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)/'base.json';q,_=recover(base,os.environ['XGBA_GEN79_HISTORY'],owner)
            z=StagedRegistry(Path(t)/'candidate.json',q,inputs)
            sha=z.prepare(GEN79)
            self.assertEqual(sha,'713b7379d61dcfd028856983074be39d4af5220818f3677e75be2f4c47421321')
            state,flash,bag,local,rev=z.recover()
            self.assertEqual((state.active,state.generation,state.boxes,len(flash),len(bag.buckets),rev),('heart-soul',79,120,7,7,sha))
            self.assertEqual(tuple((w,len(v['local_ids'])) for w,v in sorted(local.items())),(('emerald',0),('firered',0),('odyssey',2),('unbound',0)))
            self.assertEqual(dict(bag.buckets)['heart-soul'],(('key',461,1),('key',874,1)))
            self.assertEqual(dict(bag.buckets)['emerald'],())
            self.assertEqual(tuple(flash[w] for w in inputs),tuple(v[2] for v in inputs.values()))
            for op in (z.travel,z.save):
                with self.assertRaises(ValueError):op('emerald')
            self.assertEqual(base.read_bytes(),authority)
            self.assertEqual(gzip.decompress(owner.read_bytes()),authority)
if __name__=='__main__':unittest.main()
