import json, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_dex_extract import packed,union
from xgba_shared_dex_unbound import digest,extract,SHA,ORIGIN
from xgba_shared_species_store import load
from xgba_resource_sidecar import iter_resource_chunks
INPUTS=('XGBA_FIRERED_DONOR','XGBA_GHOST_GREY_DONOR','XGBA_HEART_SOUL_DONOR',
        'XGBA_MONOMYTH_DONOR','XGBA_RADICAL_RED_DONOR','XGBA_UNBOUND_DONOR')

class SharedDexUnbound(unittest.TestCase):
    def test_wrong_rom(self):
        with self.assertRaisesRegex(ValueError,'exact Unbound'):
            extract(bytes(1<<25),packed)

    @unittest.skipUnless(all(os.getenv(v) for v in INPUTS),'exact six private donors required')
    def test_six_origin_union(self):
        fr,gg,hs,mono,rr,ub=(Path(os.environ[v]).read_bytes() for v in INPUTS)
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            path,audit=union(fr,gg,Path(tmp)/'catalogue',heart_soul=hs,monomyth=mono,radical_red=rr,unbound=ub)
            self.assertEqual(audit['definitions'],5151)
            profile=audit['origins'][-1]
            self.assertEqual((profile['species'],profile['move_refs'],profile['ability_refs'],profile['levelup_entries']),
                             (1267,743,253,21870))
            self.assertEqual(set(profile['excluded']),set(map(str,[*range(252,277),412])))
            manifest=load(path)
            keys=[k for k in manifest.resources if k.startswith(ORIGIN+'.species.') and k.endswith('.definition.json')]
            self.assertEqual(len(keys),1267)
            for key in keys:
                d=json.loads(b''.join(iter_resource_chunks(manifest,key,4096)))
                self.assertEqual(d['origin']['sha256'],SHA)
                self.assertIsNone(d['evolutions'])
                self.assertEqual(set(d['graphics']),{'front.tiles','back.tiles','normal.palette','shiny.palette','icon.tiles','icon.palette'})
                for ref in d['ability_refs']+[m['move_ref'] for m in d['learnset']]:
                    self.assertIn(ref,manifest.resources)
                for kind,g in d['graphics'].items():
                    data=b''.join(iter_resource_chunks(manifest,d['canonical_id']+'.'+kind,4096))
                    self.assertEqual((len(data),digest(data)),(g['bytes'],g['sha256']))
                    if kind.startswith('icon.'):
                        off=g['address']-0x08000000
                        self.assertEqual(data,ub[off:off+g['bytes']])
                        self.assertEqual(g['bytes'],1024 if kind=='icon.tiles' else 32)
                        self.assertLessEqual(g['palette_index'],2)

if __name__=='__main__': unittest.main()
