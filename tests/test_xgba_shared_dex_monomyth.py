import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from xgba_foreign_rr_battle_diagnostic import decode_smol, MONO_PREFIX
from xgba_foreign_ghost_rowlet_pages import digest
from xgba_resource_sidecar import iter_resource_chunks
from xgba_shared_dex_extract import packed, union
from xgba_shared_dex_monomyth import extract, MONO_SHA
from xgba_shared_species_store import build, load

MONO = os.getenv('XGBA_MONOMYTH_DONOR')
DECODER = os.getenv('XGBA_SMOL_DECODER')
INPUTS = ('XGBA_FIRERED_DONOR', 'XGBA_GHOST_GREY_DONOR', 'XGBA_HEART_SOUL_DONOR')


class SharedDexMonomyth(unittest.TestCase):
    def test_wrong_donor_refused(self):
        for data in (b'bad', bytes(1 << 25)):
            with self.assertRaisesRegex(ValueError, 'exact Monomyth'):
                extract(data, packed)

    @unittest.skipUnless(MONO, 'exact Monomyth donor unavailable')
    def test_exact_catalogue(self):
        rom = Path(MONO).read_bytes()
        pages, audit = extract(rom, packed)
        self.assertEqual((audit['species'], audit['move_refs'], audit['ability_refs'],
                          audit['levelup_entries']), (402, 658, 203, 7085))
        self.assertEqual(set(audit['excluded']), {'402', '403'})
        self.assertEqual(digest(rom), MONO_SHA)
        with tempfile.TemporaryDirectory() as tmp:
            manifest = load(build(pages, Path(tmp) / 'catalogue'))
            definitions = [json.loads(v) for k, v in pages.items() if k.endswith('.definition.json')]
            self.assertEqual(len(definitions), 402)
            for d in definitions:
                self.assertEqual(d['origin']['sha256'], MONO_SHA)
                self.assertIsNone(d['evolutions'])
                self.assertIsNone(d['teachable_moves'])
                self.assertIsNone(d['egg_moves'])
                for ref in d['ability_refs'] + [r['move_ref'] for r in d['learnset']]:
                    self.assertIn(ref, manifest.resources)
                for kind, g in d['graphics'].items():
                    key = d['canonical_id'] + '.' + kind
                    page = b''.join(iter_resource_chunks(manifest, key, 4096))
                    self.assertEqual(digest(page), g['sha256'])
                    if kind.endswith('.smol'):
                        off = g['address'] - 0x08000000
                        self.assertEqual(page, rom[off:off+g['stored_bytes']])
                        if DECODER:
                            decoded = decode_smol(Path(DECODER), page, g['bytes'])
                            self.assertEqual(len(decoded), g['bytes'])
            d = json.loads(pages[MONO_PREFIX+'definition.json'])
            self.assertEqual(d['abilities_native'][0], 2)
            self.assertEqual([(x['native_move_id'], x['level']) for x in d['learnset'][:2]], [(22,1),(110,1)])
            offsets = [manifest.resources[MONO_PREFIX+tag].offset
                       for tag in ('front.smol', 'back.smol', 'normal.palette', 'shiny.palette')]
            self.assertEqual(len(set(offsets)), 4)

    @unittest.skipUnless(MONO and all(os.getenv(v) for v in INPUTS), 'exact four owner inputs unavailable')
    def test_four_origin_union(self):
        fr, ghost, hns = [Path(os.environ[v]).read_bytes() for v in INPUTS]
        with tempfile.TemporaryDirectory() as tmp:
            path, audit = union(fr, ghost, Path(tmp)/'catalogue', heart_soul=hns,
                                monomyth=Path(MONO).read_bytes())
            self.assertEqual(audit['definitions'], 2536)
            m = load(path)
            for origin in ('firered-stock.1.0', 'ghost-grey.1.0.5', 'heart-soul.2.0.6', 'monomyth.1.2'):
                self.assertIn(origin + '.species.0001.definition.json', m.resources)
            for key in ('profile.json', 'front.smol', 'back.smol', 'normal.palette', 'shiny.palette'):
                self.assertIn(MONO_PREFIX + key, m.resources)
            self.assertEqual(audit['runtime_bindings'], ['ghost-grey:rowlet -> firered-stock (diagnostic)'])


if __name__ == '__main__':
    unittest.main()
