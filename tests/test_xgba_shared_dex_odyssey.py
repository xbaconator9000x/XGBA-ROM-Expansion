import json,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_dex_extract import packed,union
from xgba_shared_dex_odyssey import digest,extract,OD_ROM_SHA,ORIGIN,apply_owner_ups
from xgba_shared_species_store import load
from xgba_resource_sidecar import iter_resource_chunks
INPUTS=('XGBA_FIRERED_DONOR','XGBA_GHOST_GREY_DONOR','XGBA_HEART_SOUL_DONOR',
        'XGBA_MONOMYTH_DONOR','XGBA_RADICAL_RED_DONOR','XGBA_UNBOUND_DONOR','XGBA_EMERALD_EXPANSION_DONOR','XGBA_ODYSSEY_DONOR')
class SharedDexOdyssey(unittest.TestCase):
    def test_wrong_donor(self):
        with self.assertRaisesRegex(ValueError,'exact Odyssey'):
            extract(bytes(1<<25),packed)
        with self.assertRaisesRegex(ValueError,'exact owner FireRed'):
            apply_owner_ups(b'bad',b'bad')

    @unittest.skipUnless(os.getenv('XGBA_FIRERED_DONOR') and os.getenv('XGBA_ODYSSEY_UPS'),'exact owner source and patch required')
    def test_owner_patch_reconstruction(self):
        base=Path(os.environ['XGBA_FIRERED_DONOR']).read_bytes()
        patch=Path(os.environ['XGBA_ODYSSEY_UPS']).read_bytes()
        out=apply_owner_ups(base,patch)
        self.assertEqual(digest(out),OD_ROM_SHA)
        if os.getenv('XGBA_ODYSSEY_DONOR'):
            self.assertEqual(out,Path(os.environ['XGBA_ODYSSEY_DONOR']).read_bytes())
        with self.assertRaisesRegex(ValueError,'exact owner Odyssey UPS'):
            apply_owner_ups(base,patch[:-1]+bytes([patch[-1]^1]))

    @unittest.skipUnless(all(os.getenv(v) for v in INPUTS),'exact eight private origin donors required')
    def test_eight_origin_union(self):
        fr,gg,hs,mono,rr,ub,ee,od=(Path(os.environ[v]).read_bytes() for v in INPUTS)
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            path,audit=union(fr,gg,Path(tmp)/'catalogue',heart_soul=hs,monomyth=mono,
                radical_red=rr,unbound=ub,emerald_expansion=ee,odyssey=od)
            self.assertEqual(audit['definitions'],7133)
            p=audit['origins'][-1]
            self.assertEqual((p['species'],p['move_refs'],p['ability_refs'],p['levelup_entries'],p['evolution_edges']),
                             (411,440,112,5609,205))
            self.assertEqual(p['unresolved_evolution_targets'],0)
            manifest=load(path)
            keys=[k for k in manifest.resources if k.startswith(ORIGIN+'.species.') and k.endswith('.definition.json')]
            self.assertEqual(len(keys),411)
            for key in keys:
                d=json.loads(b''.join(iter_resource_chunks(manifest,key,4096)))
                self.assertEqual(d['origin']['sha256'],OD_ROM_SHA)
                self.assertEqual(set(d['graphics']),{'front.tiles','back.tiles','normal.palette','shiny.palette','icon.tiles','icon.palette'})
                for ref in d['ability_refs']+[m['move_ref'] for m in d['learnset']]:
                    self.assertIn(ref,manifest.resources)
                for e in d['evolutions']:self.assertIn(e['target_ref']+'.definition.json',manifest.resources)
                for kind,g in d['graphics'].items():
                    data=b''.join(iter_resource_chunks(manifest,d['canonical_id']+'.'+kind,4096))
                    self.assertEqual((len(data),digest(data)),(g['bytes'],g['sha256']))
                    if 'icon.' in kind:
                        off=g['address']-0x08000000
                        self.assertEqual(data,od[off:off+g['bytes']])
                        self.assertEqual(g['bytes'],1024 if kind.endswith('tiles') else 32)
if __name__=='__main__':unittest.main()
