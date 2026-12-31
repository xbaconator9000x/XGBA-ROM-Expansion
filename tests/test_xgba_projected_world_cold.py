import json,os,unittest
from pathlib import Path
from xgba_projected_world_cold import *

@unittest.skipUnless(os.getenv('XGBA_PROJECTED_ADMISSION_MANIFEST'),'exact historical and fresh native projected receipts required')
class ProjectedCold(unittest.TestCase):
    def test_group(self):
        manifest=json.loads(Path(os.environ['XGBA_PROJECTED_ADMISSION_MANIFEST']).read_text())
        files={w:tuple(Path(x) for x in p) for w,p in manifest['worlds'].items()}
        inputs={w:tuple(f.read_bytes() for f in p) for w,p in files.items()}
        rows=batch(inputs,manifest['history'])
        self.assertEqual(tuple(len(r['party_ids']) for r in rows.values()),(1,1,3))
        self.assertEqual(len(rows['unbound']['native_reviewed_pockets']),5)
        self.assertEqual(tuple(rows['odyssey']['native_reviewed_pockets']),('machines','keys'))
        for w,raw in inputs.items():
            with self.assertRaises(ValueError):verify_projected(w,*raw[:3],bytes(len(raw[3])))
            self.assertEqual(tuple(digest(f.read_bytes()) for f in files[w]),tuple(digest(x) for x in raw))
if __name__=='__main__':unittest.main()
