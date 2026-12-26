"""Foreign Rowlet provider data tests; optional owner-provided exact donor."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import xgba_foreign_ghost_rowlet_pages as p
from xgba_resource_sidecar import load_manifest,iter_resource_chunks

class TestForeignGhostRowlet(unittest.TestCase):
    def test_lz_bounds(self):
        self.assertEqual(p.lz_page(bytes([16,4,0,0,0,1,2,3,4]),0x08000000,4),bytes([1,2,3,4]))
        # Single literal followed by a distance-one backreference.
        self.assertEqual(p.lz_page(bytes([16,4,0,0,64,7,0,0]),0x08000000,4),b'\x07'*4)
        for bad in [b'',bytes([16,4,0,0,128,0,0]),bytes([16,4,0,0,64,7,16,0]),bytes([16,4,0,0,0,1])]:
            with self.assertRaises(ValueError):p.lz_page(bad,0x08000000,4)
    def test_unapproved_source_and_target(self):
        with self.assertRaisesRegex(ValueError,'exact Ghost'):p.extract(bytes(33554432))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'unreviewed destination'):p.build(b'', 'radical-red',Path(d)/'no')
    @unittest.skipUnless(os.getenv('XGBA_GHOST_GREY_DONOR'),'private exact donor not available')
    def test_exact_source_pages(self):
        raw=Path(os.environ['XGBA_GHOST_GREY_DONOR']).read_bytes()
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'pack'
            manifest=p.build(raw,'firered-r51',out)
            m=load_manifest(manifest,dict(id='firered-r51',sha256=p.TARGETS['firered-r51']))
            def page(k):return b''.join(iter_resource_chunks(m,p.PREFIX+k,256))
            self.assertEqual(len(m.resources),13)
            self.assertTrue(all(r.offset>=33554432 for r in m.resources.values()))
            self.assertEqual(p.digest(page('front.tiles')),'5141607ddee18c76581d5d7931a867b399b2ca18a5bb4509fe06ed6c6fecf34c')
            self.assertEqual(p.digest(page('back.tiles')),'2399697d2273b1e3c5b8a604eaac41da3a8fc90f1bcb272bee26a04e41de9691')
            self.assertEqual(p.digest(page('normal.palette')),'74e3b0b4471611adecb75fc48b262ca8e0462fa3c361a251e867b04ef62c5a9a')
            profile=json.loads(page('profile.json'))
            self.assertEqual(profile['semantic'],'ghost-grey:rowlet')
            self.assertEqual(profile['type_ids'],[12,7])
            self.assertEqual(profile['destination_mapping'],'unallocated')
            self.assertEqual(profile['battle_effect_mapping'],'unverified')
            self.assertEqual(page('move.0021.raw')[1:5],bytes([40,7,95,35]))
            self.assertEqual(page('move.002d.raw')[1:5],bytes([0,0,100,40]))
            with self.assertRaises(ValueError):load_manifest(manifest,dict(id='firered-stock',sha256=p.TARGETS['firered-stock']))
            with self.assertRaises(FileExistsError):  # Use private exclusive file guard independently.
                with p.private_create(out/'resources.bin'):pass
            with open(m.data_path,'r+b') as f:
                f.seek(m.resources[p.PREFIX+'back.tiles'].offset);f.write(b'\xff')
            with self.assertRaises(ValueError):page('back.tiles')
if __name__=='__main__':unittest.main()
