import unittest,os,re,subprocess
from dataclasses import replace
from xgba_tardis_shared_transition import *
from test_xgba_tardis_hoenn_roster import mkmon
from xgba_tardis_fr_roster import project_fr_mon,restore_fr_mon,fr_eligible,fr_id,FR_FOREIGN_MET
from sidecar_pc import from_native
from xgba_tardis_shared_potion import checksum
from xgba_tardis_party import unpack_record,pack_record,put16,put32
from test_xgba_tardis_shared_transition import base
def as_chikorita(raw):
    _,_,b=unpack_record(raw);g=bytearray(b['G']);put16(g,0,152|(13<<11));b['G']=bytes(g);b['A']=struct.pack('<4H4B',33,45,0,0,30,30,0,0);return pack_record(raw[:32],b,raw[80:])
def frblank():
    raw=bytearray(131072)
    for i in range(14):
        at=i*4096;struct.pack_into('<HHII',raw,at+0xff4,i,0,0x08012025,1)
        struct.pack_into('<H',raw,at+0xff6,checksum(raw[at:at+FR_LAYOUT[i][1]]))
    raw[0:8]=b'\xbb\xff'+bytes(6);raw[8]=0;raw[10:14]=b'ABCD'
    check_crc(raw,{i:4096*i for i in range(14)},FR_LAYOUT,[0]);return bytes(raw)
class Test(unittest.TestCase):
    def test_native_compatible_reversible(self):
        m=mkmon();self.assertTrue(fr_eligible(m));self.assertFalse(fr_eligible(as_chikorita(m)))
        for raw in (m,m[:80]):
            f=project_fr_mon(raw);self.assertEqual(restore_fr_mon(raw,f),raw);self.assertEqual(unpack_record(f+bytes(20) if len(f)==80 else f)[2]['M'][1],FR_FOREIGN_MET)
    def test_source_pinned_cyndaquil_moves_and_pp(self):
        from xgba_tardis_machine_profiles import PINS
        sources=(('firered','TARDIS_FR_SOURCE','src/data/battle_moves.h'),('johto','TARDIS_HNS_SOURCE','src/data/moves_info.h'),('hoenn','TARDIS_EE_SOURCE','src/data/moves_info.h'))
        if not all(os.environ.get(env) for _,env,_ in sources):self.skipTest('Exact source pins not attached')
        for name,env,path in sources:
            root=os.environ[env];pin=PINS[name]
            def git(*args):return subprocess.check_output(['git','-C',root,*args],text=True)
            self.assertEqual(git('rev-parse','HEAD').strip(),pin)
            constants=git('show',pin+':include/constants/moves.h');data=git('show',pin+':'+path)
            for move,n,pp in (('TACKLE',33,35),('LEER',43,30),('EMBER',52,25),('FLAMETHROWER',53,15)):
                mid=re.search(r'\bMOVE_'+move+r'\s*(?:=\s*)?(\d+)',constants)
                body=re.search(r'\[MOVE_'+move+r'\]\s*=\s*\{(.*?)^\s*\},',data,re.M|re.S)
                self.assertEqual(int(mid[1]),n)
                self.assertEqual(int(re.search(r'\.pp\s*=\s*(\d+)\s*,',body[1])[1]),pp)
    def test_native_reviewed_move_learning_and_heal_return(self):
        h=base('hns',items=((28,1),(29,1)),machines=((616,1),))
        f,d=stage(None,'heart-soul','firered',1,h,frblank())
        mon=read_roster(f,'fr').party[0];_,_,blocks=unpack_record(mon)
        a=bytearray(blocks['A']);moves=struct.unpack_from('<4H',a)
        # Existing synthetic fixture may already know ember; fill the first
        # free slot with the source-reviewed native Flamethrower 53/15.
        slot=next(i for i,move in enumerate(moves) if not move)
        put16(a,slot*2,53);a[8+slot]=15;blocks['A']=bytes(a)
        tail=bytearray(mon[80:]);put16(tail,6,u16(tail,8))
        taught=pack_record(mon[:32],blocks,bytes(tail))
        f=write_fr(f,Roster((taught,),read_roster(f,'fr').boxes))
        _,sec,_=native(f,'fr');buf=bytearray(f)
        put_pocket(buf,sec,FR_TM,(),'fr');check_crc(buf,sec,FR_LAYOUT,[1]);f=bytes(buf)
        returned,d2=stage(d,'firered','heart-soul',2,f,h)
        restored=read_roster(returned,'hns').party[0]
        self.assertEqual(project_fr_mon(restored),taught)
        self.assertEqual(unpack_record(restored)[2]['A'],blocks['A'])
        self.assertEqual(u16(restored,86),u16(restored,88))
        self.assertEqual(global_ids(d),global_ids(d2))
        self.assertNotIn(('machines',616,1),native(returned,'hns')[2])
        # Unknown moves, duplicate slots and impossible PP are refused.
        old=read_roster(h,'hns').party[0]
        for move,pp in ((999,1),(moves[0],1),(53,16)):
            bad=bytearray(blocks['A']);put16(bad,slot*2,move);bad[8+slot]=pp
            b=dict(blocks,A=bytes(bad));badmon=pack_record(mon[:32],b,bytes(tail))
            with self.assertRaises(ValueError):restore_fr_mon(old,badmon)
    def test_three_world_and_semantic_machines(self):
        h=base('hns',items=((28,1),),machines=((605,1),(632,1),(689,1)))
        h=modern_write_roster(h,'hns',modern_read_roster(h,'hns'),fictional_roster(modern_read_roster(h,'hns')))
        e=base('ee',False,machines=((689,1),));f=frblank()
        e,d=stage(None,'heart-soul','emerald',1,h,e);f,d=stage(d,'emerald','firered',2,e,f)
        self.assertEqual(native(f,'fr')[2],(('items',13,1),('machines',312,1)))
        self.assertEqual(read_pocket(f,native(f,'fr')[1],FR_KEY,'fr'),((FR_TM_CASE,1),))
        self.assertNotIn(FR_TM_CASE,[i for _,i,_ in native(f,'fr')[2]])
        self.assertEqual(len(validate(decode_state(d)[0])),9)
        r,d=stage(d,'firered','heart-soul',3,f,h)
        self.assertEqual(read_roster(r,'hns'),read_roster(h,'hns'));self.assertEqual(len(validate(decode_state(d)[0])),9)
        self.assertIn(('machines',632,1),native(r,'hns')[2]);self.assertIn(('machines',689,1),native(r,'hns')[2]);self.assertEqual(d['pc']['generation'],4)
    def test_initial_empty_and_refuse_noncompatible(self):
        from xgba_tardis_party import FR_FLAGS,FR_GET_POKEMON
        h=base('hns');g,ss,_=native(h,'hns');p=bytearray(h)
        layout,count,party=SCHEMAS['hns'];b=ss[1]
        p[b+count]=0;p[b+party:b+party+600]=bytes(600);check_crc(p,ss,layout,[1]);h=bytes(p)
        f,d=stage(None,'heart-soul','firered',1,h,frblank());self.assertEqual(len(global_ids(d)),0);self.assertFalse(read_roster(f,'fr').party)
        _,sec,_=native(f,'fr');flag=FR_FLAGS+FR_GET_POKEMON//8;self.assertFalse(f[sec[1+flag//3968]+flag%3968]&(1<<(FR_GET_POKEMON%8)))
        r,d=stage(d,'firered','heart-soul',2,f,h);self.assertFalse(read_roster(r,'hns').party);self.assertEqual(len(global_ids(d)),0)
        with self.assertRaisesRegex(ValueError,'Invalid party'):validate_roster(Roster((),(mkmon()[:80],)+(EMPTY,)*419))
        with self.assertRaisesRegex(ValueError,'empty-party'):stage(None,'heart-soul','emerald',1,h,base('ee',False))
    def test_first_foreign_starter_is_only_owner(self):
        from test_xgba_tardis_fr_custody import fixture as acquired
        from xgba_tardis_fr_custody import hns_project
        h=base('hns',False);g,ss,_=native(h,'hns');out=bytearray(h);out[ss[0]:ss[0]+8]=b'\xbb'*7+b'\xff';check_crc(out,ss,EXPECTED_TABLE,[0]);h=bytes(out)
        f,d=stage(None,'heart-soul','firered',1,h,frblank())
        raw=acquired(ot=int.from_bytes(b'ABCD','little'));f=write_fr(f,Roster((raw,),(EMPTY,)*420))
        r,d=stage(d,'firered','heart-soul',2,f,h)
        self.assertEqual(read_roster(r,'hns').party,(hns_project(raw),));self.assertEqual(len(global_ids(d)),1)
        _,ss,_=native(r,'hns');flag=ss[2]+0x198c+0x0890//8-EXPECTED_TABLE[2][0];self.assertTrue(r[flag]&1)
        a,d=stage(d,'heart-soul','firered',3,r,f);self.assertEqual(read_roster(a,'fr').party,(raw,));self.assertEqual(a,f);self.assertEqual(len(global_ids(d)),1)
    def test_escrow_and_collision(self):
        m=mkmon();r=fictional_roster(read_roster(base('hns'),'hns'))
        party=list(r.party);party[2]=as_chikorita(party[2])
        boxes=list(r.boxes);boxes[49]=as_chikorita(boxes[49]+m[80:])[:80]
        pc=from_native(Roster(tuple(party),tuple(boxes)));q=reconcile(pc,page(pc,0),page(pc,0).native,next_campaign='fr')
        projected=page(q,0);self.assertEqual(len(projected.native.party),5);self.assertEqual(projected.native.boxes[49],EMPTY)
        final=reconcile(q,projected,projected.native,next_campaign='hns')
        self.assertEqual(final.party,pc.party);self.assertEqual(final.slots,pc.slots)
        fboxes=list(projected.native.boxes);fboxes[49]=fboxes[0];fboxes[0]=EMPTY
        with self.assertRaisesRegex(ValueError,'escrowed'):reconcile(q,projected,Roster(projected.native.party,tuple(fboxes)),next_campaign='hns')
        all_bad=replace(pc,party=(as_chikorita(m),));all_bad=reconcile(all_bad,page(all_bad,0),page(all_bad,0).native,next_campaign='fr')
        with self.assertRaisesRegex(ValueError,'No compatible'):page(all_bad,0)
if __name__=='__main__':unittest.main()
