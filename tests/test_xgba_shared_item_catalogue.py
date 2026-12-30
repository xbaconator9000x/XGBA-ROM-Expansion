import json,os,sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_dex_extract import packed,union
from xgba_shared_item_catalogue import extract,digest,FR_ID,GG_ID,RR_ID,HNS_ID,EE_ID,UB_ID,OD_ID
from xgba_shared_species_store import load
from xgba_resource_sidecar import iter_resource_chunks
from xgba_foreign_rr_battle_diagnostic import decode_smol
from xgba_foreign_ghost_rowlet_pages import lz_page
INPUTS=('XGBA_FIRERED_DONOR','XGBA_GHOST_GREY_DONOR','XGBA_HEART_SOUL_DONOR',
        'XGBA_MONOMYTH_DONOR','XGBA_RADICAL_RED_DONOR','XGBA_UNBOUND_DONOR',
        'XGBA_EMERALD_EXPANSION_DONOR','XGBA_ODYSSEY_DONOR')

class SharedItems(unittest.TestCase):
    def test_bad_origin_and_donor(self):
        with self.assertRaisesRegex(ValueError,'unknown item origin'):extract(b'bad','unknown',packed)
        with self.assertRaisesRegex(ValueError,'exact item donor'):extract(b'bad',FR_ID,packed)

    @unittest.skipUnless(os.getenv('XGBA_R164_NATIVE_BUNDLE'),'exact original FireRed donor required')
    def test_native_fr_lucky_egg_origin_only(self):
        with zipfile.ZipFile(os.environ['XGBA_R164_NATIVE_BUNDLE']) as z:
            fr=z.read('campaigns/firered.gba')
        pages,audit=extract(fr,FR_ID,packed)
        self.assertEqual((audit['items'],audit['reviewed_held_identities']),(307,5))
        d=json.loads(pages[FR_ID+'.item.00c5.definition.json'])
        self.assertEqual(d['reviewed_held_identity']['key'],'held:LUCKY_EGG')
        self.assertEqual(d['transfer_policy'],'origin-local')
        self.assertIsNone(d['existing_bag_rule'])
        self.assertEqual(d['native_behavior_review']['destination_behavior'],'native-unmapped')
        self.assertEqual((d['native_behavior_review']['xp_control'],d['native_behavior_review']['xp_held']),(69,103))
        self.assertTrue(d['native_behavior_review']['held_item_retained'])
        self.assertNotIn('native_behavior_review',json.loads(pages[FR_ID+'.item.00c8.definition.json']))

    @unittest.skipUnless(os.getenv('XGBA_R164_NATIVE_BUNDLE'),'exact original H&S donor required')
    def test_native_hns_lucky_egg_origin_only(self):
        with zipfile.ZipFile(os.environ['XGBA_R164_NATIVE_BUNDLE']) as z:
            hns=z.read('campaigns/heart-soul.gba')
        pages,audit=extract(hns,HNS_ID,packed)
        self.assertEqual((audit['items'],audit['reviewed_held_identities']),(898,4))
        d=json.loads(pages[HNS_ID+'.item.01d6.definition.json'])
        self.assertEqual(d['reviewed_held_identity']['key'],'held:LUCKY_EGG')
        self.assertEqual(d['transfer_policy'],'origin-local')
        self.assertIsNone(d['existing_bag_rule'])
        self.assertEqual(d['native_behavior_review']['destination_behavior'],'native-unmapped')
        self.assertEqual((d['native_behavior_review']['xp_control'],d['native_behavior_review']['xp_held']),(14,21))
        pretty=json.loads(pages[HNS_ID+'.item.009c.definition.json'])
        self.assertIsNone(pretty['reviewed_held_identity'])
        self.assertNotIn('native_behavior_review',pretty)

    @unittest.skipUnless(all(os.getenv(v) for v in INPUTS),'exact eight owned donors required')
    def test_eight_origin_union_with_items(self):
        fr,gg,hs,mono,rr,ub,ee,od=(Path(os.environ[v]).read_bytes() for v in INPUTS)
        by_origin={FR_ID:fr,GG_ID:gg,HNS_ID:hs,RR_ID:rr,EE_ID:ee,UB_ID:ub,OD_ID:od}
        hashes={k:digest(v) for k,v in by_origin.items()}
        decoder=os.getenv('XGBA_SMOL_DECODER')
        seen=set();n=0
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            p,audit=union(fr,gg,Path(tmp)/'catalogue',heart_soul=hs,monomyth=mono,radical_red=rr,
                unbound=ub,emerald_expansion=ee,odyssey=od,include_items=True)
            self.assertEqual(audit['definitions'],7133)
            self.assertEqual(audit['item_definitions'],4213)
            counts={d['origin']:(d['items'],d['held_effect_records'],d['reviewed_held_identities'],
                   d['existing_bag_rules'],d['dynamic_icons_unresolved']) for d in audit['item_origins']}
            self.assertEqual(counts,{FR_ID:(307,70,5,153,0),GG_ID:(315,78,1,0,0),
                RR_ID:(748,340,3,0,0),HNS_ID:(898,368,4,220,108),EE_ID:(873,366,3,177,108),UB_ID:(723,308,2,1,0),OD_ID:(349,90,3,3,0)})
            m=load(p);read=lambda k:b''.join(iter_resource_chunks(m,k,4096))
            defs=[json.loads(read(k)) for k in m.resources if '.item.' in k and k.endswith('.definition.json')]
            self.assertEqual(len(defs),4213)
            for d in defs:
                rom=by_origin[d['origin']['id']]
                self.assertEqual(d['origin']['sha256'],hashes[d['origin']['id']])
                if not d['graphics']:self.assertEqual(d['graphics_status'],'native-dynamic-unresolved')
                for k,g in d['graphics'].items():
                    b=read(d['canonical_id']+'.'+k)
                    self.assertEqual((len(b),digest(b)),(g['bytes'],g['sha256']))
                    if k.endswith('.smol'):
                        off=g['address']-0x08000000
                        self.assertEqual(b,rom[off:off+g['bytes']])
                        if decoder and g['sha256'] not in seen:
                            self.assertEqual(len(decode_smol(Path(decoder),b,288)),288)
                            seen.add(g['sha256'])
                    elif d['origin']['id'] in (HNS_ID,EE_ID):
                        off=g['address']-0x08000000
                        self.assertEqual(b,rom[off:off+32])
                    else:
                        self.assertEqual(b,lz_page(rom,g['address'],g['decoded_bytes']))
                    n+=1
            self.assertEqual(n,7993)
            get=lambda origin,i:json.loads(read(f'{origin}.item.{i:04x}.definition.json'))
            for origin,i in ((FR_ID,186),(GG_ID,186),(RR_ID,186),(HNS_ID,442),(EE_ID,442),(OD_ID,186)):
                self.assertEqual(get(origin,i)['reviewed_held_identity']['key'],'held:CHOICE_BAND')
                self.assertEqual(get(origin,i)['reviewed_held_identity']['destination_behavior'],'native-unmapped')
                self.assertEqual(get(origin,i)['transfer_policy'],'origin-local')
            lucky=get(FR_ID,197)
            self.assertEqual(lucky['reviewed_held_identity']['key'],'held:LUCKY_EGG')
            self.assertEqual(lucky['native_behavior_review']['xp_held'],103)
            self.assertEqual(lucky['native_behavior_review']['xp_control'],69)
            self.assertEqual(lucky['transfer_policy'],'origin-local')
            self.assertEqual(lucky['reviewed_held_identity']['destination_behavior'],'native-unmapped')
            self.assertIsNone(lucky['existing_bag_rule'])
            # Equal IDs do not conflate differently named Ghost Grey items.
            self.assertIsNone(get(GG_ID,200)['reviewed_held_identity'])
            self.assertIsNone(get(GG_ID,13)['existing_bag_rule'])
            self.assertIsNone(get(GG_ID,139)['existing_bag_rule'])
            self.assertNotEqual(get(GG_ID,139)['hold_parameter_native'],get(FR_ID,139)['hold_parameter_native'])
            self.assertEqual(get(GG_ID,192)['native_declared_item_id'],255)
            self.assertEqual(get(GG_ID,192)['native_slot'],192)
            self.assertEqual(get(FR_ID,13)['existing_bag_rule']['semantic'],'item:POTION')
            self.assertEqual(get(HNS_ID,28)['existing_bag_rule']['semantic'],'item:POTION')
            self.assertEqual(get(FR_ID,289)['existing_bag_rule']['semantic'],'tm:FOCUS_PUNCH')
            self.assertEqual(get(HNS_ID,582)['graphics_status'],'native-dynamic-unresolved')
            self.assertEqual(get(UB_ID,339)['native_declared_item_id'],376)
            self.assertEqual(get(UB_ID,339)['native_slot'],339)
            self.assertIsNone(get(UB_ID,339)['native_machine_move_id'])
            self.assertEqual(get(UB_ID,13)['existing_bag_rule']['semantic'],'item:POTION')
            self.assertEqual(get(UB_ID,503)['graphics_status'],'native-static-palette-unresolved')
            self.assertNotIn('icon.palette',get(UB_ID,503)['graphics'])
            self.assertIsNotNone(get(UB_ID,88)['native_name_pointer'])
            self.assertEqual(get(OD_ID,297)['native_machine_move_id'],331)
            self.assertEqual(get(OD_ID,307)['existing_bag_rule']['policy'],'reusable')
            self.assertTrue(get(OD_ID,328)['existing_bag_rule']['regional_local'])
            self.assertEqual(get(OD_ID,48)['native_declared_item_id'],174)
            self.assertEqual(get(EE_ID,582)['native_machine_move_id'],264)
            self.assertEqual(get(EE_ID,632)['native_machine_move_id'],261)
            self.assertIsNone(get(EE_ID,632)['existing_bag_rule'])
            self.assertEqual(get(EE_ID,632)['transfer_policy'],'origin-local')
            self.assertEqual(get(EE_ID,442)['hold_effect_native'],25)
        print(f'Exact item graph pages {n}; unique expansion Smol icons decoded {len(seen)}')
        if decoder:self.assertGreater(len(seen),300)

if __name__=='__main__':unittest.main()

