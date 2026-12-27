"""Trainer custody and exact private native identity/obedience witness."""
import json,os,sys,unittest,subprocess
from pathlib import Path
from zipfile import ZipFile
from dataclasses import replace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_trainer_identity import *
from xgba_trainer_identity import _read
from xgba_shared_pc_ledger import Binding,Revision,View,Position,Owned,Checkpoint,Ledger
from xgba_shared_pc_bag import Joint,encode,decode,SCHEMA,TRAINER_SCHEMA,seed
from regional_bag import RegionalLedger

class Portable(unittest.TestCase):
    def setUp(self):
        self.t=Trainer(bytes.fromhex('bbd5'),0,0xce83b5ae)
    def card(self,owner=None,n=100):
        who=owner or self.t
        c=bytearray(n);c[:4]=(12345).to_bytes(4,'little');c[4:8]=who.ot_id.to_bytes(4,'little')
        c[19]=2;c[20:27]=who.name+b'\xff'*(7-len(who.name))
        return bytes(c)
    def test_full_id_name_gender_and_document(self):
        t=self.t
        self.assertEqual((t.tid,t.sid),(0xb5ae,0xce83));self.assertEqual(Trainer.from_doc(json.loads(json.dumps(t.doc()))),t)
        for q in (replace(t,ot_id=t.ot_id^0x10000),replace(t,name=b'\xbb')):
            self.assertTrue(same_owner(t,self.card()));self.assertFalse(same_owner(q,self.card()))
        # OT identity comparison by name + entire ID; player gender is stored
        # separately and compared on every campaign checkpoint.
        self.assertNotEqual(replace(t,gender=1),t)
        for bad in ({},dict(t.doc(),name='BBd5'),dict(t.doc(),gender=True),dict(t.doc(),ot_id=-1)):
            with self.assertRaises(ValueError):Trainer.from_doc(bad)
    def test_projected_ot_refuses_change_and_ledger_is_versioned(self):
        t=self.t;c=self.card();key=c[:8].hex()
        b=Binding(key,RR,'test',(Revision(0,c,(View(RR,(c,),self.card(n=58)),View(GG,(c,),c[:80]))),))
        bs=(b,);verify_binding_ots(bs)
        # Same PID/full ID but changed OT name still must refuse.
        changed=self.card(replace(t,name=b'\xbc'))
        bad=Binding(key,RR,'test',(Revision(0,c,(View(RR,(c,),None),View(GG,(changed,),None))),))
        with self.assertRaisesRegex(ValueError,'original trainer'):verify_binding_ots((bad,))
        row=(Owned(key,0,Position('party',0)),)
        ledger=Ledger(RR,0,row,(Checkpoint(RR,1,'a'*64,row),Checkpoint(GG,1,'b'*64,row)))
        bag=RegionalLedger((),((GG,()),(RR,())),RR,0)
        j=Joint(ledger,bag,t);encoded=encode(j,bs)
        self.assertEqual(encoded['schema'],TRAINER_SCHEMA)
        self.assertEqual(decode(encoded,bs,expected_trainer=t),j)
        old=encode(Joint(ledger,bag),bs);self.assertEqual(old['schema'],SCHEMA)
        self.assertIsNone(decode(old,bs).trainer)
        with self.assertRaisesRegex(ValueError,'missing or changed'):decode(old,bs,expected_trainer=t)
        forged=dict(encoded,trainer=replace(t,ot_id=t.ot_id^0x10000).doc())
        with self.assertRaisesRegex(ValueError,'missing or changed'):decode(forged,bs,expected_trainer=t)

P=Path(os.getenv('XGBA_R90_INPUT','/not-provided'))
@unittest.skipUnless(P.is_dir(),'owner private exact native receipts required')
class Native(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom={GG:(P/'ghost.exact.gba').read_bytes(),RR:(P/'rr.exact.gba').read_bytes(),HNS:Path(os.environ['XGBA_R90_HNS']).read_bytes()}
        cls.arc=ZipFile(P/'R83-opening-three-final-native-private.zip')
        cls.gg=ZipFile(P/'XGBA-R76-native-boxed-private.zip');cls.rr=ZipFile(P/'XGBA-R73-evolved-return-private.zip')
        cls.flash={GG:cls.gg.read('ghost-withdrawn-normal.sav'),RR:cls.rr.read('native/rr-normal-evolved.sav')}
        cls.native={w:capture(w,cls.rom[w],f) for w,f in cls.flash.items()}
    def test_three_world_same_trainer_native_acquisitions(self):
        t=seal_initial(self.rom[HNS],self.arc.read('journey-rerun/johto-native.sav'))
        self.assertEqual(t.ot_id,0x661ec062)
        for w,file,n in ((HNS,'johto-native.sav',0),(FR,'fr-live2.sav',1),(GG,'gg-arrival.sav',1),(GG,'ghost-rival-native.sav',2),(HNS,'johto-native-return.sav',2),(HNS,'johto-three-native.sav',3),(HNS,'johto-wild-native.sav',3)):
            f=self.arc.read('journey-rerun/'+file);s=_read(w,f)
            self.assertEqual(s.player,t);self.assertEqual(len(s.party),n)
            self.assertTrue(all(same_owner(t,c) for c in s.party))
    def test_first_visit_projection_and_progressed_refusal(self):
        h=self.arc.read('journey-rerun/johto-native.sav');t=seal_initial(self.rom[HNS],h)
        seed=ZipFile(P/'XGBA-Private-Ghost-R52-Native-Seed.zip').read('ghost-native-seed.sav')
        old=capture(GG,self.rom[GG],seed)
        changed=first_visit(t,HNS,self.rom[HNS],h,GG,self.rom[GG],seed)
        s=capture(GG,self.rom[GG],changed);self.assertEqual(s.player,t)
        self.assertEqual(digest(changed),'a7a966eac5c10f078bba01c0b776855c50ab567e9502c876d9b5f6c437741c6f')
        self.assertEqual(old.storage,s.storage);self.assertEqual(old.party,s.party)
        z=old.sections[0];self.assertTrue(all(a==b or i in {*range(z,z+9),*range(z+10,z+14),z+0xff6,z+0xff7} for i,(a,b) in enumerate(zip(seed,changed))))
        with self.assertRaisesRegex(ValueError,'first-visit'):first_visit(t,HNS,self.rom[HNS],h,GG,self.rom[GG],self.flash[GG])
        with self.assertRaisesRegex(ValueError,'identity differs'):first_visit(t,RR,self.rom[RR],self.flash[RR],GG,self.rom[GG],seed)
    def test_legacy_independent_trainer_and_exact_native_ram(self):
        gg,rr=self.native[GG],self.native[RR];self.assertNotEqual(gg.player,rr.player)
        self.assertEqual([same_owner(gg.player,x) for x in gg.party],[False,True])
        self.assertEqual([same_owner(rr.player,x) for x in rr.party],[True,False])
        # All native projections retain original full OT, not new regional ID.
        self.assertEqual([ot_header(x) for x in gg.party],[ot_header(x) for x in rr.party])
        for s,raw,address in ((gg,self.gg.read('cold.bin'),0x020245d8),(rr,self.rr.read('cold/native.bin'),0x02024588)):
            self.assertEqual(verify_live(s.player,s.world,s.flash,raw,address),s.player)
            tampered=bytearray(raw);tampered[address-0x02000000+12]^=1
            with self.assertRaisesRegex(ValueError,'live/save'):verify_live(s.player,s.world,s.flash,tampered,address)
        with self.assertRaisesRegex(ValueError,'identity differs'):verify_same(gg.player,gg,rr)
        # Explicit V2 seed rejects the old independent-trainer test fixture
        # before touching either PC/bag or attempting a stage.
        from xgba_shared_pc_rr_ghost import profiles
        from xgba_shared_pc_ledger import read
        ps=profiles();snaps=tuple(read(ps[w],self.rom[w],self.flash[w]) for w in (GG,RR))
        with self.assertRaisesRegex(ValueError,'identity differs'):seed(GG,snaps,(),self.rom,trainer=gg.player)
    @unittest.skipUnless(os.getenv('XGBA_R90_COLD_PROBE'),'native mGBA cold probe executable required')
    def test_cold_first_visit_live_native_identity(self):
        import tempfile
        h=self.arc.read('journey-rerun/johto-native.sav');t=seal_initial(self.rom[HNS],h)
        empty=ZipFile(P/'XGBA-Private-Ghost-R52-Native-Seed.zip').read('ghost-native-seed.sav')
        changed=first_visit(t,HNS,self.rom[HNS],h,GG,self.rom[GG],empty);z=capture(GG,self.rom[GG],changed).sections[0]
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'seed';f.write_bytes(changed);i=Path(td)/'identity';i.write_bytes(changed[z:z+14])
            result=subprocess.check_output([os.environ['XGBA_R90_COLD_PROBE'],str(P/'ghost.exact.gba'),str(f),str(i)],text=True)
        self.assertIn('PASS native cold first visit empty party, exact player fields, entire Flash unchanged',result)
        print(result,end='')
    @unittest.skipUnless(os.getenv('XGBA_R90_PROBE'),'native mGBA probe executable required')
    def test_native_ownership_and_badge_branch(self):
        import tempfile
        r,g=self.native[RR],self.native[GG]
        own=r.flash[r.sections[0]:r.sections[0]+14];other=g.flash[g.sections[0]:g.sections[0]+14]
        for w,s in ((GG,g),(RR,r)):
            verify_native_abi(w,self.rom[w])
            with tempfile.TemporaryDirectory() as td:
                f=Path(td)/'fixture';f.write_bytes(own+s.party[0]+other)
                result=subprocess.check_output([os.environ['XGBA_R90_PROBE'],str(P/('ghost.exact.gba' if w==GG else 'rr.exact.gba')),str(f)],text=True)
            self.assertEqual(len(result.splitlines()),6)
            self.assertIn('canonical own level=16 badge_fixture=0 is_other=0 disobey_branch=0',result)
            self.assertIn('genuinely different original OT level=16 badge_fixture=0 is_other=1 disobey_branch=1',result)
            self.assertIn('same TID different SID level=16 badge_fixture=0 is_other=1 disobey_branch=1',result)
            print(w,result,end='')
if __name__=='__main__':unittest.main()
