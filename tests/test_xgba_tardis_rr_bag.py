import os,struct,unittest
from dataclasses import replace
from pathlib import Path
from xgba_tardis_rr_bag import *
from regional_bag import RegionalLedger
from xgba_tardis_machine_bag import load_profiles
import xgba_tardis_ghost_bag as ghost

class RRBag(unittest.TestCase):
    def setUp(self):
        p=os.environ.get('XGBA_RADICAL_RED_DONOR');s=os.environ.get('XGBA_RR_BAG_SEED')
        if not p or not s:self.skipTest('exact private RR donor and ordinary native Save required')
        self.rom=Path(p).read_bytes();self.raw=Path(s).read_bytes();self.g,self.s,self.ix,self.a=slots(self.rom,self.raw)
        self.ledger=RegionalLedger((('item:GREAT_BALL','single-use',7),('item:POKE_BALL','single-use',2),('item:POTION','single-use',2),('tm:THUNDERBOLT','single-use',1)),((PROFILE.name,()),),PROFILE.name,3)
        self.fr=load_profiles()['firered']
    def rewrite(self,raw=None,ledger=None,**kw):
        r=self.raw if raw is None else raw;l=self.ledger if ledger is None else ledger
        return rewrite(self.rom,r,l,expected_sha=kw.get('expected_sha',digest(r)),expected_save_generation=kw.get('expected_save_generation',self.g))
    def synthetic(self,name,rows,raw=None):
        r=bytearray(self.raw if raw is None else raw)
        off,n,_=FIELDS[name]
        for at,value in zip(self.ix[off:off+n*4],b''.join(struct.pack('<HH',i,q) for i,q in rows+[(0,0)]*(n-len(rows)))):r[at]=value
        return bytes(r)
    def test_projection(self):
        out=self.rewrite()
        self.assertEqual(capture(self.rom,out),(self.ledger.shared[:-1],()))
        self.assertEqual(self.rewrite(out),out)
        self.assertEqual(checked_sections(out,RR_LAYOUT),(self.g,self.s))
        # Potion first row belongs to section13 tail; ball row to fixed sector30.
        self.assertTrue(all(i in self.ix for i,(a,b) in enumerate(zip(self.raw,out)) if a!=b))
        self.assertIn(self.s[13]+0x450,self.ix)
        self.assertIn(30*4096,self.ix)
        self.assertEqual(out[:0xe000] if self.s[1]>=0xe000 else out[0xe000:0x1c000],self.raw[:0xe000] if self.s[1]>=0xe000 else self.raw[0xe000:0x1c000])
    def test_local_tm_and_item(self):
        localraw=self.synthetic('keys',[(364,1)],self.synthetic('items',[(14,4)]))
        localraw=self.synthetic('machines',[(307,1)],localraw)
        local=capture(self.rom,localraw)[1]
        l=replace(self.ledger,buckets=((PROFILE.name,local),))
        out=self.rewrite(localraw,l)
        self.assertEqual(slots(self.rom,out)[3]['machines'],slots(self.rom,localraw)[3]['machines'])
        self.assertEqual(slots(self.rom,out)[3]['items'][:2],((14,4),(13,2)))
        self.assertEqual(slots(self.rom,out)[3]['keys'],slots(self.rom,localraw)[3]['keys'])
        self.assertEqual(capture(self.rom,out)[1],local)
        self.assertIn(('machines',307,1),dict(stage_depart(self.rom,out,l,3,self.fr).buckets)[PROFILE.name])
    def test_fail_closed(self):
        for kw in ({'expected_sha':'0'*64},{'expected_save_generation':self.g+1}):
            with self.assertRaises(ValueError):self.rewrite(**kw)
        with self.assertRaises(ValueError):self.rewrite(ledger=replace(self.ledger,active='firered'))
        with self.assertRaises(ValueError):self.rewrite(ledger=replace(self.ledger,shared=(('item:POKE_BALL','single-use',100),)))
        with self.assertRaises(ValueError):native(self.rom[:-1],self.raw)
        with self.assertRaises(ValueError):native(self.rom,self.synthetic('balls',[(4,1),(4,1)]))
        with self.assertRaises(ValueError):native(self.rom,self.synthetic('balls',[(13,1)]))
        with self.assertRaises(ValueError):native(self.rom,self.synthetic('balls',[(0,0),(4,1)]))
        with self.assertRaises(ValueError):native(self.rom,self.synthetic('machines',[(307,1)]))
        with self.assertRaises(ValueError):self.rewrite(self.synthetic('items',[(14,1)]))
        with self.assertRaises(ValueError):stage_depart(self.rom,self.raw,self.ledger,2,self.fr)
        bad=bytearray(self.raw);bad[30*4096+0xff0]=1
        with self.assertRaises(ValueError):native(self.rom,bad)
    def test_preserves_local_slot_or_refuses_hole(self):
        raw=self.synthetic('items',[(13,1),(14,4)])
        l=replace(self.ledger,buckets=((PROFILE.name,capture(self.rom,raw)[1]),))
        self.assertEqual(slots(self.rom,self.rewrite(raw,l))[3]['items'][:2],((13,2),(14,4)))
        with self.assertRaises(ValueError):self.rewrite(raw,replace(l,shared=()))
    def test_actual_native_toss_save(self):
        p=os.environ.get('XGBA_RR_BAG_NATIVE_AFTER')
        if not p:self.skipTest('actual controller-driven RR Save absent')
        out=Path(p).read_bytes();self.assertEqual(native(self.rom,out)[0],self.g+1)
        self.assertEqual(capture(self.rom,out),((('item:GREAT_BALL','single-use',6),('item:POKE_BALL','single-use',2),('item:POTION','single-use',1)),()))
        a=stage_depart(self.rom,out,self.ledger,3,self.fr)
        self.assertEqual(a.shared,(('item:GREAT_BALL','single-use',6),('item:POKE_BALL','single-use',2),('item:POTION','single-use',1),('tm:THUNDERBOLT','single-use',1)))
    def test_native_ram_cold_readback(self):
        p=os.environ.get('XGBA_RR_BAG_NATIVE_AFTER');r=os.environ.get('XGBA_RR_BAG_COLD_RAM')
        if not p or not r:self.skipTest('actual cold native RAM dump absent')
        raw=Path(p).read_bytes();ram=Path(r).read_bytes()
        self.assertEqual(len(ram),0x40000)
        a=slots(self.rom,raw)[3]
        for name,address,count in POCKETS:
            self.assertEqual(tuple(struct.iter_unpack('<HH',ram[address-0x02000000:address-0x02000000+4*count])),a[name])
    def test_exact_two_world_ledger(self):
        p=os.environ.get('XGBA_GHOST_GREY_DONOR');s=os.environ.get('XGBA_GHOST_BAG_NATIVE_AFTER');r=os.environ.get('XGBA_RR_BAG_NATIVE_AFTER')
        if not p or not s or not r:self.skipTest('both actual native Saves required')
        gg=Path(p).read_bytes();src=Path(s).read_bytes();actual=Path(r).read_bytes()
        local=ghost.capture(gg,src)[1];g=ghost.native(gg,src)[0]
        ledger=RegionalLedger((('item:GREAT_BALL','single-use',7),('item:POKE_BALL','single-use',3),('item:POTION','single-use',2),('tm:THUNDERBOLT','single-use',1)),((ghost.PROFILE.name,local),(PROFILE.name,())),ghost.PROFILE.name,2)
        rr=ghost.stage_depart(gg,src,ledger,2,PROFILE)
        self.assertEqual(rr.shared,self.ledger.shared)
        self.assertEqual(self.rewrite(ledger=rr),self.rewrite())
        back=stage_depart(self.rom,actual,rr,3,ghost.PROFILE)
        returned=ghost.rewrite(gg,src,back,expected_sha=digest(src),expected_save_generation=g)
        self.assertEqual(ghost.capture(gg,returned),((('item:GREAT_BALL','single-use',6),('item:POKE_BALL','single-use',2)),local))
        self.assertEqual(project(back,ghost.PROFILE)[0].escrow,(('item:POTION','single-use',1),('tm:THUNDERBOLT','single-use',1)))
if __name__=='__main__':unittest.main()
