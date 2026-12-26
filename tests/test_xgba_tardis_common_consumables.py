"""Source-backed synthetic native Flash tests; not a real game playthrough."""
import json, unittest
from pathlib import Path
from xgba_tardis_shared_transition import *
from xgba_tardis_machine_bag import MEDICINE,BALLS,BERRIES,ORDINARY,SHARED_ITEMS,PROFILE_PATH
from test_xgba_tardis_shared_transition import base
from test_xgba_tardis_fr_shared import frblank

def berries(raw,mode,rows):
    _,s,_=native(raw,mode);buf=bytearray(raw)
    f=FIELDS[mode]['berries'];put_pocket(buf,s,f,rows,mode)
    check_crc(buf,s,SCHEMAS[mode][0],[sid for sid,_,_ in field_spans(s,f,mode)])
    return bytes(buf)


class CommonConsumables(unittest.TestCase):
    def test_pinned_all_40_and_layout(self):
        facts=json.loads(PROFILE_PATH.read_text())['profiles']
        profiles=load_profiles()
        for mode in ('hns','ee','fr'):
            p=profiles[PROFILE[mode]]
            self.assertEqual({r.semantic for r in p.rules if r.semantic.startswith('item:')},SHARED_ITEMS)
            self.assertEqual(facts[p.name]['native_pockets'],{k:list(v) for k,v in FIELDS[mode].items()})
        self.assertEqual(len(MEDICINE|BALLS|BERRIES|ORDINARY),40)
        self.assertEqual(profiles['johto'].native[1].semantic,'item:POKE_BALL')
        self.assertEqual(profiles['firered'].native[1].semantic,'item:MASTER_BALL')
        self.assertEqual(profiles['firered'].native[22].semantic,'item:SUPER_POTION')
        self.assertNotIn(('item:SUPER_POTION','single-use'),profiles['borrius'].shared)
        self.assertNotIn(('item:POKE_BALL','single-use'),profiles['talrega'].shared)
    def test_shared_three_world_acquire_consume_return(self):
        h=base('hns',items=((28,4),(29,2),(43,1)),balls=((1,5),(3,2)),machines=((605,1),(689,1)))
        e=base('ee',False,machines=((689,1),));f=frblank()
        f,d=stage(None,'heart-soul','firered',1,h,f)
        self.assertEqual(set(native(f,'fr')[2]),{('items',13,4),('items',22,2),('items',14,1),('balls',4,5),('balls',2,2),('machines',312,1)})
        # Simulate native consumption and purchase by changing only actual
        # native pockets, not canonical ledger; ordinary MR checksum.
        buf=bytearray(f);_,s,_=native(f,'fr')
        put_pocket(buf,s,FR_ITEMS,((13,3),(22,2),(14,1),(24,1)),'fr')
        put_pocket(buf,s,FR_BALLS,((4,4),(2,2)),'fr')
        check_crc(buf,s,FR_LAYOUT,[1]);f=bytes(buf)
        e,d2=stage(d,'firered','emerald',2,f,e)
        self.assertEqual(set(native(e,'ee')[2]),{('items',28,3),('items',29,2),('items',43,1),('items',33,1),('balls',1,4),('balls',3,2),('machines',689,1),('machines',605,1)})
        out,d3=stage(d2,'emerald','heart-soul',3,e,h)
        self.assertEqual(set(native(out,'hns')[2]),{('items',28,3),('items',29,2),('items',43,1),('items',33,1),('balls',1,4),('balls',3,2),('machines',689,1),('machines',605,1)})
        self.assertEqual(global_ids(d),global_ids(d3))
        self.assertEqual(native(out,'hns')[0],native(h,'hns')[0])
    def test_berries_three_world_return_and_pouch(self):
        h=berries(base('hns',machines=((605,1),)),'hns',((514,4),(520,2),(574,1)))
        f=bytearray(frblank());_,sec,_=native(f,'fr')
        put_pocket(f,sec,FR_KEY,((361,1),),'fr')
        flag=FR_FLAGS+FR_GOT_BERRY_POUCH//8;sid=1+flag//3968;at=sec[sid]+flag%3968
        f[at]=0x2a;f[at+1]=0x42;check_crc(f,sec,FR_LAYOUT,[1,sid])
        f,d=stage(None,'heart-soul','firered',1,h,bytes(f))
        self.assertEqual(read_pocket(f,sec,FR_BERRIES,'fr'),((133,4),(139,2)))
        self.assertEqual(read_pocket(f,sec,FR_KEY,'fr'),((361,1),(364,1),(365,1)))
        self.assertEqual(f[at],0xaa);self.assertEqual(f[at+1],0x42)
        f=berries(f,'fr',((133,3),(135,1),(139,2)))
        e,d2=stage(d,'firered','emerald',2,f,base('ee',False))
        self.assertEqual(read_pocket(e,native(e,'ee')[1],EE_BERRIES,'ee'),((514,3),(516,1),(520,2)))
        # R21 never captured the dormant berry pocket. With its marker
        # absent, authentic old nonempty bytes must fail, not disappear.
        old=dict(d2);old.pop('berry_pockets')
        self.assertRaisesRegex(ValueError,'Legacy dormant berry pocket',stage,old,'emerald','heart-soul',3,e,h)
        out,d3=stage(d2,'emerald','heart-soul',3,e,h)
        self.assertEqual(set(read_pocket(out,native(out,'hns')[1],HNS_BERRIES,'hns')), {(514,3),(516,1),(520,2),(574,1)})
        self.assertEqual(global_ids(d),global_ids(d3))
        self.assertEqual(d3['berry_pockets'],['ee','fr','hns'])
    def test_berry_only_and_native_key_capacity(self):
        h=berries(base('hns'),'hns',((514,1),))
        f,d=stage(None,'heart-soul','firered',1,h,frblank())
        self.assertEqual(read_pocket(f,native(f,'fr')[1],FR_KEY,'fr'),((365,1),))
        full=bytearray(frblank());_,sec,_=native(full,'fr')
        put_pocket(full,sec,FR_KEY,tuple((2000+i,1) for i in range(30)),'fr')
        check_crc(full,sec,FR_LAYOUT,[1]);basebytes=bytes(full)
        self.assertRaisesRegex(ValueError,'capacity',stage,None,'heart-soul','firered',1,h,basebytes)
        self.assertEqual(bytes(full),basebytes)
        with self.assertRaisesRegex(ValueError,'capacity'):put_pocket(full,sec,FR_BERRIES,((133,1000),),'fr')
        with self.assertRaisesRegex(ValueError,'capacity'):put_pocket(full,sec,FR_BERRIES,tuple((1500+i,1) for i in range(44)),'fr')
        put_pocket(full,sec,FR_ITEMS,((133,1),),'fr');check_crc(full,sec,FR_LAYOUT,[1])
        with self.assertRaisesRegex(ValueError,'wrong native pocket'):native(full,'fr')
    def test_cross_section_encrypted_full_medicine_pocket(self):
        h=base('hns');_,s,_=native(h,'hns');buf=bytearray(h)
        put16(buf,s[0]+0xac,0x52a1)
        expected=tuple((1000+i,1+i) for i in range(92))
        for k,f in FIELDS['hns'].items():put_pocket(buf,s,f,expected if k=='items' else (), 'hns')
        self.assertEqual(field_spans(s,HNS_MEDICINE,'hns'),[(1,s[1]+0xe28,344),(2,s[2],24)])
        buf[s[2]+24:s[2]+28]=b'KEEP';check_crc(buf,s,EXPECTED_TABLE,[0,1,2])
        # Noncontiguous physical sectors: logical mapping and footer bytes
        # must be honoured, not a slice across the native footer.
        old=bytes(buf);buf[s[2]:s[2]+4096]=old[s[5]:s[5]+4096];buf[s[5]:s[5]+4096]=old[s[2]:s[2]+4096]
        raw=bytes(buf);_,sec,_=native(raw,'hns')
        self.assertEqual(read_pocket(raw,sec,HNS_MEDICINE,'hns'),expected)
        out=bytearray(raw);allow=put_pocket(out,sec,HNS_MEDICINE,expected[:-1], 'hns')
        check_crc(out,sec,EXPECTED_TABLE,[1,2]);check_changes(raw,out,allow,sec,[1,2])
        self.assertEqual(read_pocket(out,sec,HNS_MEDICINE,'hns'),expected[:-1])
        self.assertEqual(out[sec[2]+24:sec[2]+28],b'KEEP')
        self.assertEqual(out[sec[1]+0xff4:sec[1]+0xff6],raw[sec[1]+0xff4:sec[1]+0xff6])
        self.assertEqual(checked_sections(out,EXPECTED_TABLE),(1,sec))
    def test_wrong_pocket_and_capacity_fail_closed(self):
        raw=bytearray(frblank());_,s,_=native(raw,'fr')
        put_pocket(raw,s,FR_ITEMS,((4,1),),'fr');check_crc(raw,s,FR_LAYOUT,[1])
        with self.assertRaisesRegex(ValueError,'wrong native pocket'):native(raw,'fr')
        with self.assertRaisesRegex(ValueError,'capacity'):put_pocket(raw,s,FR_BALLS,tuple((200+i,1) for i in range(14)),'fr')
    def test_unverified_world_escrow_not_remapped(self):
        p=load_profiles()
        rows=(('item:MASTER_BALL','single-use',1),('item:SUPER_POTION','single-use',2),('item:POTION','single-use',3))
        ledger=RegionalLedger(rows,(('johto',()),('borrius',()),('talrega',())), 'johto',1)
        ub=depart(ledger,p['johto'],(('items',28,3),('items',29,2),('balls',4,1)),1,p['borrius'])
        self.assertEqual(project(ub,p['borrius'])[0].native,((13,3),))
        od=depart(ub,p['borrius'],(('items',13,2),),2,p['talrega'])
        self.assertEqual(project(od,p['talrega'])[0].native,())
        self.assertEqual(project(od,p['talrega'])[0].escrow,(('item:MASTER_BALL','single-use',1),('item:POTION','single-use',2),('item:SUPER_POTION','single-use',2)))

if __name__=='__main__':unittest.main()
