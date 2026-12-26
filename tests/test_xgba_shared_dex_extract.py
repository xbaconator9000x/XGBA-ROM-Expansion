import json,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_dex_extract import FR,GG,extract,union
from xgba_foreign_mount import resolve
from xgba_shared_species_store import load
from xgba_resource_sidecar import iter_resource_chunks
from xgba_foreign_ghost_rowlet_pages import digest
class SharedDex(unittest.TestCase):
    def test_wrong_donor_refused(self):
        with self.assertRaises(ValueError):extract(b'bad',FR)
    @unittest.skipUnless(os.getenv('XGBA_GHOST_GREY_DONOR') and os.getenv('XGBA_FIRERED_DONOR'),'exact owner inputs unavailable')
    def test_exact_union(self):
        fr=Path(os.environ['XGBA_FIRERED_DONOR']).read_bytes();gg=Path(os.environ['XGBA_GHOST_GREY_DONOR']).read_bytes()
        with tempfile.TemporaryDirectory() as d:
            p,audit=union(fr,gg,Path(d)/'catalogue');m=load(p)
            self.assertEqual(audit['definitions'],707);a,b=audit['origins']
            self.assertEqual((a['species'],a['forms'],len(a['excluded']),a['evolution_edges']),(386,27,25,184))
            self.assertEqual((b['species'],b['forms'],len(b['excluded']),b['evolution_edges'],b['unresolved_evolution_targets']),(294,0,117,130,7))
            def read(key):return b''.join(iter_resource_chunks(m,key,256))
            n=0
            for key in m.resources:
                if not key.endswith('.definition.json'):continue
                n+=1;v=json.loads(read(key));cid=v['canonical_id'];self.assertEqual(key,cid+'.definition.json')
                self.assertIn(v['origin']['sha256'],(FR.sha,GG.sha))
                for k,g in v['graphics'].items():self.assertEqual(digest(read(cid+'.'+k)),g['sha256'])
                if 'base_definition'in v:self.assertIn(v['base_definition']+'.definition.json',m.resources)
                else:
                    for ref in v['ability_refs']:self.assertIn(ref,m.resources)
                    for step in v['learnset']:self.assertIn(step['move_ref'],m.resources)
            self.assertEqual(n,707)
            row=json.loads(read('ghost-grey.1.0.5.species.0001.definition.json'));bulb=json.loads(read('firered-stock.1.0.species.0001.definition.json'))
            self.assertNotEqual(row['canonical_id'],bulb['canonical_id']);self.assertEqual(row['types_native'],[12,7]);self.assertEqual(bulb['types_native'],[12,3])
            self.assertNotEqual(row['name_raw'],bulb['name_raw']);self.assertEqual(row['evolutions'][0]['param'],17);self.assertEqual(bulb['evolutions'][0]['param'],16)
            self.assertEqual(resolve(fr,p,'ghost-grey.1.0.5.species.0001')[1],resolve(fr,p,'ghost-grey:rowlet')[1])
            with self.assertRaises(ValueError):resolve(fr,p,'ghost-grey.1.0.5.species.0002')
if __name__=='__main__':unittest.main()
