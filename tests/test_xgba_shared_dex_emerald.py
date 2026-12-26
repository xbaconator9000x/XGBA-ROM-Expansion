import json, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_dex_extract import packed,union
from xgba_shared_dex_emerald import digest,extract,SHA,ORIGIN
from xgba_shared_species_store import load
from xgba_resource_sidecar import iter_resource_chunks
from xgba_foreign_rr_battle_diagnostic import decode_smol
INPUTS=('XGBA_FIRERED_DONOR','XGBA_GHOST_GREY_DONOR','XGBA_HEART_SOUL_DONOR',
        'XGBA_MONOMYTH_DONOR','XGBA_RADICAL_RED_DONOR','XGBA_UNBOUND_DONOR','XGBA_EMERALD_EXPANSION_DONOR')

class SharedDexEmerald(unittest.TestCase):
    def test_wrong_rom(self):
        with self.assertRaisesRegex(ValueError,'exact pinned Emerald Expansion'):
            extract(bytes(1<<25),packed)

    @unittest.skipUnless(all(os.getenv(v) for v in INPUTS),'exact seven private donors required')
    def test_seven_origin_union(self):
        fr,gg,hs,mono,rr,ub,ee=(Path(os.environ[v]).read_bytes() for v in INPUTS)
        decoder=os.getenv('XGBA_SMOL_DECODER')
        seen=set(); pages_count=0
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            path,audit=union(fr,gg,Path(tmp)/'catalogue',heart_soul=hs,monomyth=mono,
                radical_red=rr,unbound=ub,emerald_expansion=ee)
            self.assertEqual(audit['definitions'],6722)
            profile=audit['origins'][-1]
            self.assertEqual((profile['species'],profile['move_refs'],profile['ability_refs'],profile['levelup_entries'],
                profile['teachable_entries'],profile['egg_entries'],profile['evolution_edges'],profile['offspring_only_edges']),
                (1571,773,317,22955,50945,4387,686,9))
            self.assertEqual(set(profile['excluded']),{'1435'})
            self.assertEqual(profile['unresolved_evolution_targets'],0)
            self.assertEqual((profile['form_edges'],profile['unresolved_form_refs']),(8857,0))
            manifest=load(path)
            keys=[k for k in manifest.resources if k.startswith(ORIGIN+'.species.') and k.endswith('.definition.json')]
            self.assertEqual(len(keys),1571)
            for key in keys:
                d=json.loads(b''.join(iter_resource_chunks(manifest,key,4096)))
                self.assertEqual(d['origin']['sha256'],SHA)
                for ref in d['ability_refs']+[m['move_ref'] for m in d['learnset']]+d['teachable_refs']+d['egg_refs']:
                    self.assertIn(ref,manifest.resources)
                for ref in d['form_refs']:
                    self.assertIn(ref+'.definition.json',manifest.resources)
                for e in d['evolutions']:
                    self.assertIn(e['target_ref']+'.definition.json',manifest.resources)
                    self.assertEqual(e['is_evolution'],e['method']!=0)
                for kind,g in d['graphics'].items():
                    data=b''.join(iter_resource_chunks(manifest,d['canonical_id']+'.'+kind,4096))
                    self.assertEqual((len(data),digest(data)),(g['bytes'],g['sha256']))
                    off=g['address']-0x08000000
                    if 'icon.' in kind:
                        self.assertEqual(data,ee[off:off+g['bytes']])
                        self.assertEqual(g['bytes'],1024 if kind.endswith('tiles') else 32)
                        self.assertLess(g['palette_index'],6)
                    if kind.endswith('.smol'):
                        self.assertEqual(data,ee[off:off+g['bytes']])
                        if decoder and g['sha256'] not in seen:
                            decoded=decode_smol(Path(decoder),data,g['decoded_bytes'])
                            self.assertEqual(len(decoded),g['decoded_bytes'])
                            seen.add(g['sha256'])
                    pages_count+=1
        print(f'Emerald Expansion graphics/icon pages {pages_count}; unique Smol streams decoded {len(seen)}')
        if decoder:self.assertGreater(len(seen),1000)

if __name__=='__main__': unittest.main()
