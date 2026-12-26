import json,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_dex_extract import packed,union
from xgba_shared_dex_hns import cid,extract,move_ref
from xgba_foreign_mount import resolve
from xgba_shared_species_store import load
from xgba_resource_sidecar import iter_resource_chunks
from xgba_foreign_ghost_rowlet_pages import digest

INPUTS=('XGBA_FIRERED_DONOR','XGBA_GHOST_GREY_DONOR','XGBA_HEART_SOUL_DONOR')

class SharedDexHeartSoul(unittest.TestCase):
    def test_wrong_donor_refused(self):
        with self.assertRaisesRegex(ValueError,'exact pinned'):extract(b'bad',packed)

    @unittest.skipUnless(all(os.getenv(v) for v in INPUTS),'exact owner inputs unavailable')
    def test_three_origin_union(self):
        fr,ghost,hns=[Path(os.environ[v]).read_bytes() for v in INPUTS]
        with tempfile.TemporaryDirectory() as tmp:
            p,audit=union(fr,ghost,Path(tmp)/'catalogue',heart_soul=hns);m=load(p)
            self.assertEqual(audit['definitions'],2134)
            _,_,h=audit['origins']
            self.assertEqual((h['species'],len(h['excluded']),h['move_refs'],h['ability_refs']), (1427,96,776,298))
            self.assertEqual((h['level_up'],h['teachable'],h['egg'],h['evolution_edges'],h['unresolved_evolution_targets']),
                             (22103,61410,4202,725,0))
            read=lambda k:b''.join(iter_resource_chunks(m,k,4096))
            key=lambda i:cid(i)+'.definition.json'
            defs=[json.loads(read(k)) for k in m.resources if k.startswith('heart-soul.2.0.6.species.') and k.endswith('.definition.json')]
            self.assertEqual(len(defs),1427)
            for d in defs:
                for kind,g in d['graphics'].items():
                    data=read(d['canonical_id']+'.'+kind)
                    self.assertEqual(digest(data),g['sha256'])
                    off=g['address']-0x08000000
                    if g['codec']!='raw-4bpp':
                        self.assertEqual(data,hns[off:off+g['bytes']])
                for ref in d['form_refs']+[e['target_ref'] for e in d['evolutions']]:
                    self.assertEqual(ref+'.definition.json' in m.resources,ref not in d['unavailable_form_refs'],ref)
                for ref in d['ability_refs']+d['teachable_refs']+d['egg_refs']+[s['move_ref'] for s in d['learnset']]:
                    self.assertIn(ref,m.resources)
            cyndaquil=json.loads(read(key(155)))
            self.assertEqual(cyndaquil['national_dex_native'],155)
            self.assertEqual(cyndaquil['abilities_native'],[66,0,18])
            bulb=json.loads(read(key(1)))
            self.assertEqual(bulb['evolutions'][0]['target_ref'],cid(2))
            self.assertEqual((bulb['graphics']['front.tiles']['decoded_bytes'],bulb['graphics']['back.tiles']['bytes']),(4096,440))
            self.assertIn(cid(1523),json.loads(read(key(778)))['form_refs'])
            pound=json.loads(read(move_ref(1)))
            self.assertEqual((pound['power'],pound['pp']),(40,35))
            self.assertEqual(resolve(fr,p,'ghost-grey.1.0.5.species.0001')[1],resolve(fr,p,'ghost-grey:rowlet')[1])
            with self.assertRaises(ValueError):resolve(fr,p,cid(155))

if __name__=='__main__':unittest.main()
