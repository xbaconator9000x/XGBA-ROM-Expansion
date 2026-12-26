import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from xgba_resource_sidecar import iter_resource_chunks
from xgba_shared_dex_extract import packed, union
from xgba_shared_dex_rr import digest, extract, RR_SHA
from xgba_shared_species_store import load

INPUTS = ('XGBA_FIRERED_DONOR', 'XGBA_GHOST_GREY_DONOR', 'XGBA_HEART_SOUL_DONOR',
          'XGBA_MONOMYTH_DONOR', 'XGBA_RADICAL_RED_DONOR')


class SharedDexRadicalRed(unittest.TestCase):
    def test_wrong_donor_refused(self):
        with self.assertRaisesRegex(ValueError, 'exact Radical Red'):
            extract(bytes(1 << 25), packed)

    @unittest.skipUnless(all(os.getenv(v) for v in INPUTS), 'exact five private donors required')
    def test_five_origin_union(self):
        fr, gg, hs, mono, rr = (Path(os.environ[v]).read_bytes() for v in INPUTS)
        with tempfile.TemporaryDirectory() as temp:
            path, audit = union(fr, gg, Path(temp)/'catalogue', heart_soul=hs, monomyth=mono, radical_red=rr)
            self.assertEqual(audit['definitions'], 3884)
            profile = audit['origins'][-1]
            self.assertEqual((profile['species'], profile['move_refs'], profile['ability_refs'], profile['levelup_entries']),
                             (1348, 781, 254, 22089))
            self.assertEqual(set(profile['excluded']), set(map(str, [*range(252,277),412,920])))
            manifest = load(path)
            keys = [k for k in manifest.resources if k.startswith('radical-red.4.1.species.') and k.endswith('.definition.json')]
            self.assertEqual(len(keys), 1348)
            for key in keys:
                d = json.loads(b''.join(iter_resource_chunks(manifest, key, 4096)))
                self.assertEqual(d['origin']['sha256'], RR_SHA)
                self.assertIsNone(d['evolutions'])
                for ref in d['ability_refs'] + [m['move_ref'] for m in d['learnset']]:
                    self.assertIn(ref, manifest.resources)
                for kind, g in d['graphics'].items():
                    data = b''.join(iter_resource_chunks(manifest, d['canonical_id']+'.'+kind, 4096))
                    self.assertEqual((len(data), digest(data)), (g['bytes'], g['sha256']))


if __name__ == '__main__':
    unittest.main()
