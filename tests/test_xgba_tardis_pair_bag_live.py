import os,unittest,struct,json,subprocess,sys,tempfile
from pathlib import Path
from dataclasses import replace
from xgba_tardis_pair_bag_live import *

ROOT=Path(os.environ.get('XGBA_PAIR_BAG_LIVE_FIXTURES','/not-provided'))
PAIR=Path(os.environ.get('XGBA_PAIR_FIXTURES','/not-provided'))
class PairBagLive(unittest.TestCase):
    def test_bad_snapshot_and_merge(self):
        with self.assertRaises(ValueError):parse_snapshot(b'')
        p=LivePlan(GG,'00'*32,'01'*32,'02'*32,((MEMORY,1,2),))
        with self.assertRaises(ValueError):merge_live_bytes(p,((MEMORY,2,3),))
        with self.assertRaises(ValueError):merge_live_bytes(p,((0,1,2),))
        self.assertEqual(len(p.encode()),112)

    @unittest.skipUnless(ROOT.exists(),'native private snapshots required')
    def test_native_bag_plans(self):
        for world,donor_var,save_var,count in ((GG,'XGBA_GHOST_GREY_DONOR','XGBA_GHOST_BAG_NATIVE_AFTER',2),(RR,'XGBA_RADICAL_RED_DONOR','XGBA_RR_BAG_NATIVE_AFTER',3)):
            with self.subTest(world=world):
                adapter=region(world);rom=Path(os.environ[donor_var]).read_bytes();raw=Path(os.environ[save_var]).read_bytes()
                snap=(ROOT/world/'before.bin').read_bytes();s,g,_,key,fields,old=live_read(world,rom,raw,snap)
                l=RegionalLedger((('item:GREAT_BALL','single-use',4),('item:POKE_BALL','single-use',5),('item:POTION','single-use',3),('tm:THUNDERBOLT','single-use',1)),((world,adapter.capture(rom,raw)[1]),),world,9)
                new,p=plan(world,rom,raw,l,snap,expected_sha=digest(raw),expected_save_generation=g)
                self.assertEqual(len(p.changes),count);self.assertEqual(p.encode(),(ROOT/world/'plan.bin').read_bytes())
                self.assertEqual(new,(ROOT/world/'after.sav').read_bytes())
                self.assertEqual(adapter.capture(rom,new)[1],adapter.capture(rom,raw)[1])
                self.assertEqual(key!=0,world==GG)
                # Each of six independent malformed snapshots refuses before any plan.
                for i in (36,68,72,76,80,HEADER+fields['balls'][0]-MEMORY+2):
                    bad=bytearray(snap);bad[i]^=1
                    with self.assertRaises(ValueError):plan(world,rom,raw,l,bytes(bad),expected_sha=digest(raw),expected_save_generation=g)
                bad=bytearray(snap);bad[HEADER+s.sb2-MEMORY+10]^=1
                with self.assertRaises(ValueError):live_read(world,rom,raw,bytes(bad))
                # Exact unmodified fields are rechecked; a stale local item byte refuses.
                k='key' if world==GG else 'keys'
                bad=bytearray(snap);bad[HEADER+fields[k][0]-MEMORY+2]^=1
                with self.assertRaises(ValueError):live_read(world,rom,raw,bytes(bad))

    @unittest.skipUnless(ROOT.exists() and PAIR.exists(),'exact private pair saves and resident snapshots required')
    def test_composed_actual_saved_checkpoints(self):
        prior=(PAIR/'R67-foreign/r67-full2/ghost-normal.sav').read_bytes()
        gs=(PAIR/'R68-native/r68-play2/rival-actual.sav').read_bytes()
        rs=(PAIR/'R65-Private/normal-town.sav').read_bytes()
        rr_after=Path(os.environ['XGBA_RR_BAG_NATIVE_AFTER']).read_bytes()
        gd=Path(os.environ['XGBA_GHOST_GREY_DONOR']).read_bytes();rd=Path(os.environ['XGBA_RADICAL_RED_DONOR']).read_bytes()
        snapg=(ROOT/'pair'/GG/'before.bin').read_bytes();snapr=(ROOT/'pair'/RR/'before.bin').read_bytes()
        snapafter=(ROOT/'pair'/'rr-after'/'before.bin').read_bytes()
        doc=party.initialize(prior,rs);l=RegionalLedger((),((GG,()),(RR,())),GG,0)
        whole=encode_state(doc,l);self.assertEqual(decode_state(json.loads(json.dumps(whole))),(doc,l))
        out,d1,l1,p1=pair_stage(doc,l,GG,RR,0,gs,rs,gd,rd,snapg,snapr)
        self.assertEqual(len(p1.changes),172);self.assertEqual(d1['flash'][RR]['sha256'],digest(out))
        self.assertEqual(out,(ROOT/'pair'/'combined.sav').read_bytes());self.assertEqual(p1.encode(),(ROOT/'pair'/'combined-plan.bin').read_bytes())
        self.assertEqual(radical.capture(rd,out)[0],(('item:POKE_BALL','single-use',10),))
        out2,d2,l2,p2=pair_stage(d1,l1,RR,GG,1,rr_after,gs,rd,gd,snapafter,snapg)
        self.assertEqual(len(p2.changes),3);self.assertEqual(d2['flash'][GG]['sha256'],digest(out2))
        self.assertEqual(out2,(ROOT/'pair'/'reverse.sav').read_bytes());self.assertEqual(p2.encode(),(ROOT/'pair'/'reverse-plan.bin').read_bytes())
        self.assertEqual(ghost.capture(gd,out2)[0],(('item:GREAT_BALL','single-use',6),('item:POKE_BALL','single-use',2)))
        self.assertEqual(project(l2,ghost.PROFILE)[0].escrow,(('item:POTION','single-use',1),))
        # The exact dormant party alias and generation are indispensable.
        s=parse_snapshot(snapr);bad=bytearray(snapr);bad[HEADER+0x024284]^=1
        with self.assertRaises(ValueError):pair_stage(doc,l,GG,RR,0,gs,rs,gd,rd,snapg,bytes(bad))
        with self.assertRaises(ValueError):pair_stage(doc,replace(l,generation=1),GG,RR,0,gs,rs,gd,rd,snapg,snapr)
        self.assertEqual(encode_state(doc,l),whole)
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);state=d/'state.json';state.write_text(json.dumps(whole))
            outputs=[d/'candidate.sav',d/'candidate.json',d/'plan.bin']
            args=[sys.executable,str(Path(__file__).resolve().parents[1]/'tools/xgba_tardis_pair_bag_live.py'),GG,RR,'0',str(state),str(PAIR/'R68-native/r68-play2/rival-actual.sav'),str(PAIR/'R65-Private/normal-town.sav'),os.environ['XGBA_GHOST_GREY_DONOR'],os.environ['XGBA_RADICAL_RED_DONOR'],str(ROOT/'pair'/GG/'before.bin'),str(ROOT/'pair'/RR/'before.bin'),*map(str,outputs)]
            p=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(outputs[0].read_bytes(),out);self.assertEqual(outputs[2].read_bytes(),p1.encode())
            self.assertEqual(decode_state(json.loads(outputs[1].read_text())),(d1,l1))
            again=subprocess.run(args,capture_output=True,text=True);self.assertNotEqual(again.returncode,0)
            self.assertEqual(outputs[0].read_bytes(),out)

if __name__=='__main__':unittest.main()
