import os,unittest,struct
from pathlib import Path
from dataclasses import replace
from xgba_tardis_rr_tm import *
from regional_bag import RegionalLedger
from xgba_tardis_machine_bag import load_profiles
import xgba_tardis_ghost_bag as ghost
import xgba_tardis_pair_ledger as pair

class RRMachine(unittest.TestCase):
    def setUp(self):
        r=os.environ.get('XGBA_RADICAL_RED_DONOR');p=os.environ.get('XGBA_RR_TM_BASELINE')
        if not r or not p:self.skipTest('exact private donor and ordinary native baseline needed')
        self.rom=Path(r).read_bytes();self.raw=Path(p).read_bytes();self.g,_,_=native(self.rom,self.raw)
        self.fixt=teaching_fixture(self.rom,self.raw,expected_sha=digest(self.raw),expected_save_generation=self.g)
        self.shared,self.local=capture(self.rom,self.fixt)
        self.l=RegionalLedger(self.shared,((PROFILE.name,self.local),),PROFILE.name,1)
    def test_exact_item_only_projection(self):
        self.assertEqual(self.fixt,Path(os.environ['XGBA_RR_TM_STAGED']).read_bytes())
        self.assertEqual(party_cards(self.raw),party_cards(self.fixt))
        self.assertIn((SEMANTIC,POLICY,1),self.shared);self.assertEqual(self.local,(('keys',CASE,1),))
        self.assertNotIn(ITEM,rr.PROFILE.native)
        self.assertEqual(rewrite(self.rom,self.fixt,self.l,expected_sha=digest(self.fixt),expected_save_generation=self.g),self.fixt)
    def test_reusable_policy_and_origin_escrow(self):
        p=load_profiles()['firered']
        fr=stage_depart(self.rom,self.fixt,self.l,1,p)
        self.assertIn((SEMANTIC,POLICY,1),project(fr,p)[0].escrow)
        self.assertFalse(any(i==ITEM for i,q in project(fr,p)[0].native))
        # Single-use FR TM35 is a different semantic-policy key even though
        # it is the same native raw number and move name.
        self.assertEqual(p.native[ITEM].policy,'single-use')
        g=ghost.PROFILE
        away=stage_depart(self.rom,self.fixt,self.l,1,g)
        self.assertIn((SEMANTIC,POLICY,1),project(away,g)[0].escrow)
        self.assertIn(('keys',CASE,1),dict(away.buckets)[PROFILE.name])
        incoming=depart(away,g,[('balls',3,5),('balls',4,2)],2,PROFILE)
        out=rewrite(self.rom,self.fixt,incoming,expected_sha=digest(self.fixt),expected_save_generation=self.g)
        self.assertEqual(capture(self.rom,out)[0],(('item:GREAT_BALL','single-use',5),('item:POKE_BALL','single-use',2),('item:POTION','single-use',1),(SEMANTIC,POLICY,1)))
        self.assertEqual(party_cards(out),party_cards(self.fixt))
    def test_machine_removal_restore_and_fail_closed(self):
        empty=replace(self.l,shared=tuple(x for x in self.shared if x[0]!=SEMANTIC))
        out=rewrite(self.rom,self.fixt,empty,expected_sha=digest(self.fixt),expected_save_generation=self.g)
        self.assertNotIn((SEMANTIC,POLICY,1),capture(self.rom,out)[0])
        self.assertEqual(rewrite(self.rom,out,self.l,expected_sha=digest(out),expected_save_generation=self.g),self.fixt)
        for bad in (replace(self.l,active='firered'),replace(self.l,shared=((SEMANTIC,POLICY,2),)),replace(self.l,buckets=())):
            with self.assertRaises(ValueError):rewrite(self.rom,self.fixt,bad,expected_sha=digest(self.fixt),expected_save_generation=self.g)
        with self.assertRaises(ValueError):rewrite(self.rom,self.raw,replace(self.l,buckets=()),expected_sha=digest(self.raw),expected_save_generation=self.g)
        with self.assertRaises(ValueError):rewrite(self.rom,self.fixt,self.l,expected_sha='0'*64,expected_save_generation=self.g)
        with self.assertRaises(ValueError):teaching_fixture(self.rom,self.fixt,expected_sha=digest(self.fixt),expected_save_generation=self.g)
        with self.assertRaises(ValueError):native(self.rom[:-1],self.fixt)
    def test_unreviewed_local_machine_is_immutable(self):
        _,_,ix,_=rr.slots(self.rom,self.fixt)
        # Explicit synthetic second regional machine. Numeric ID307 is not
        # interpreted as a foreign semantic by the reviewed TM35 adapter.
        o=bytearray(self.fixt);off=rr.FIELDS['machines'][0]+4
        for at,value in zip(ix[off:off+4],struct.pack('<HH',307,1)):o[at]=value
        raw=bytes(o);shared,local=capture(self.rom,raw)
        self.assertIn(('machines',307,1),local)
        l=replace(self.l,buckets=((PROFILE.name,local),))
        self.assertEqual(rewrite(self.rom,raw,l,expected_sha=digest(raw),expected_save_generation=self.g),raw)
        # Removing reviewed TM35 here would make a native hole in front of
        # the local TM; refuse rather than hiding/deleting or relocating it.
        with self.assertRaises(ValueError):rewrite(self.rom,raw,replace(l,shared=tuple(x for x in shared if x[0]!=SEMANTIC)),expected_sha=digest(raw),expected_save_generation=self.g)
    def test_actual_teach_and_cold_native_move(self):
        p=os.environ.get('XGBA_RR_TM_NATIVE_AFTER');q=os.environ.get('XGBA_RR_TM_ORIGINAL_AFTER')
        if not p or not q:self.skipTest('actual native original and resident teaching Save needed')
        a=Path(p).read_bytes();b=Path(q).read_bytes()
        first=verify_teach(self.rom,self.fixt,a);self.assertEqual(first,verify_teach(self.rom,self.fixt,b))
        self.assertEqual((first['native_move_id'],first['learned_move_ref'],first['policy'],first['pp']),(53,MOVE_REF,POLICY,15))
        # Native learned move remains exact in checkpoint; the existing
        # pair translator must refuse unreviewed cross-game move execution.
        _,old=party_cards(self.fixt);_,new=party_cards(a)
        with self.assertRaises(ValueError):pair.immutable(new[0],old[0],pair.RR)
        # Expanded regional TM ledger rejects unsupported quantity stacking;
        # safe bag-only return preserves the actual learned native card bytes.
        away=stage_depart(self.rom,a,self.l,1,ghost.PROFILE)
        back=depart(away,ghost.PROFILE,[('balls',3,5),('balls',4,2)],2,PROFILE)
        restored=rewrite(self.rom,a,back,expected_sha=digest(a),expected_save_generation=self.g+1)
        self.assertEqual(party_cards(restored),party_cards(a))
        cold=os.environ.get('XGBA_RR_TM_COLD_RAM')
        if cold:
            ram=Path(cold).read_bytes();self.assertEqual(ram[0x24284:0x24284+600],b''.join(new))
            self.assertEqual(struct.unpack_from('<HH',ram,0x3c41c),(ITEM,1))
        with self.assertRaises(ValueError):verify_teach(self.rom,self.fixt,self.fixt)
if __name__=='__main__':unittest.main()
