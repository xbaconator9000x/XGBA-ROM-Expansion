import json,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_dex_extract import packed,union
from xgba_shared_dex_icons import attach_icons,digest
from xgba_shared_species_store import load
from xgba_resource_sidecar import iter_resource_chunks,load_manifest,MAX_MANIFEST_BYTES,MAX_SHARED_MANIFEST_BYTES
from xgba_rr_foreign_icon import extract_icon,PREFIX
INPUTS=('XGBA_FIRERED_DONOR','XGBA_GHOST_GREY_DONOR','XGBA_HEART_SOUL_DONOR',
        'XGBA_MONOMYTH_DONOR','XGBA_RADICAL_RED_DONOR','XGBA_UNBOUND_DONOR',
        'XGBA_EMERALD_EXPANSION_DONOR','XGBA_ODYSSEY_DONOR')
ORIGINS=('firered-stock.1.0','ghost-grey.1.0.5','heart-soul.2.0.6','monomyth.1.2',
         'radical-red.4.1','unbound.2.1.1.1','emerald-expansion.79dd4369','odyssey.44c7e3ea')

class SharedDexIcons(unittest.TestCase):
    def test_wrong_donor(self):
        with self.assertRaisesRegex(ValueError,'exact icon donor'):
            attach_icons(bytes(1<<25),'ghost-grey.1.0.5',{},packed)

    @unittest.skipUnless(all(os.getenv(v) for v in INPUTS),'eight exact owned donors required')
    def test_native_icon_union(self):
        from collections import Counter
        roms=[Path(os.environ[v]).read_bytes() for v in INPUTS]
        fr,gg,hs,mono,rr,ub,ee,od=roms
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            p,audit=union(fr,gg,Path(tmp)/'catalogue',heart_soul=hs,monomyth=mono,radical_red=rr,
                          unbound=ub,emerald_expansion=ee,odyssey=od)
            self.assertEqual(audit['definitions'],7133)
            counts=Counter();female=Counter();page_count=0
            self.assertGreater(p.stat().st_size,MAX_MANIFEST_BYTES)
            self.assertLessEqual(p.stat().st_size,MAX_SHARED_MANIFEST_BYTES)
            with self.assertRaisesRegex(ValueError,"Manifest exceeds size limit"):
                load_manifest(p)
            m=load(p)
            read=lambda key:b''.join(iter_resource_chunks(m,key,4096))
            donors=dict(zip(ORIGINS,roms))
            for key in m.resources:
                if not key.endswith('.definition.json'):continue
                d=json.loads(read(key));o=d['origin']['id'];r=donors[o]
                g=d['graphics'];counts[o]+=1
                if o=='monomyth.1.2':
                    self.assertNotIn('icon.tiles',g)
                    self.assertEqual(d['native_icon_pixels_status'],'unresolved-native-compressed-format')
                    self.assertIn('icon.palette',g)
                else:
                    self.assertIn('icon.tiles',g);self.assertIn('icon.palette',g)
                if 'female.icon.tiles' in g:
                    female[o]+=1
                    self.assertIn('female.icon.palette',g)
                for kind,prov in g.items():
                    if 'icon.' not in kind:continue
                    page=read(d['canonical_id']+'.'+kind)
                    off=prov['address']-0x08000000
                    self.assertEqual((len(page),digest(page)),(prov['bytes'],prov['sha256']))
                    self.assertEqual(page,r[off:off+len(page)])
                    self.assertEqual(len(page),1024 if kind.endswith('tiles') else 32)
                    page_count+=1
            self.assertEqual(dict(counts),dict(zip(ORIGINS,(413,294,1427,402,1348,1267,1571,411))))
            self.assertEqual(dict(female),{'heart-soul.2.0.6':7,'emerald-expansion.79dd4369':10})
            self.assertEqual(page_count,13898)
            rowlet=extract_icon(gg)
            for kind in ('icon.tiles','icon.palette'):
                self.assertEqual(read('ghost-grey.1.0.5.species.0001.'+kind),rowlet[PREFIX+kind])
            print('Native icon palettes and pixels: 13898 exact readbacks; 6731 full species/form records and 17 female variants; 402 Monomyth palettes only')

if __name__=='__main__':unittest.main()
