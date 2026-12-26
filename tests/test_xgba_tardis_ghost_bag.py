import os, struct, unittest
from pathlib import Path
from dataclasses import replace
from xgba_tardis_ghost_bag import *
from xgba_tardis_machine_bag import load_profiles
from regional_bag import RegionalLedger

class GhostBag(unittest.TestCase):
    def setUp(self):
        p=os.environ.get('XGBA_GHOST_GREY_DONOR');s=os.environ.get('XGBA_GHOST_BAG_SEED')
        if not p or not s:self.skipTest('exact private Ghost donor and normal save required')
        self.rom=Path(p).read_bytes();self.raw=Path(s).read_bytes();self.g,self.s,self.key,self.arrays=slots(self.rom,self.raw)
        self.original=partition(PROFILE,native(self.rom,self.raw)[2]);self.fr=load_profiles()['firered']
        self.ledger=RegionalLedger((('item:GREAT_BALL','single-use',7),('item:POKE_BALL','single-use',3),('item:POTION','single-use',2),('tm:THUNDERBOLT','single-use',1)),((PROFILE.name,self.original[1]),),PROFILE.name,2)
    def rewrite(self,raw=None,ledger=None,**kw):
        r=self.raw if raw is None else raw;l=self.ledger if ledger is None else ledger
        return rewrite(self.rom,r,l,expected_sha=kw.get('expected_sha',digest(r)),expected_save_generation=kw.get('expected_save_generation',self.g))
    def synthetic(self,name,rows,raw=None):
        out=bytearray(self.raw if raw is None else raw);o,n,_=FIELDS[name];at=self.s[1]+o
        out[at:at+n*4]=b''.join(struct.pack('<HH',i,q^self.key) for i,q in rows+[(0,0)]*(n-len(rows)))
        a=self.s[1];struct.pack_into('<H',out,a+0xff6,checksum(out[a:a+FR_LAYOUT[1][1]]))
        return bytes(out)
    def test_projection_and_departure(self):
        out=self.rewrite()
        self.assertEqual(capture(self.rom,out),((('item:GREAT_BALL','single-use',7),('item:POKE_BALL','single-use',3)),self.original[1]))
        after=stage_depart(self.rom,out,self.ledger,2,self.fr)
        self.assertEqual(after.shared,self.ledger.shared)
        self.assertEqual(dict(after.buckets)[PROFILE.name],self.original[1])
        self.assertEqual(project(after,self.fr)[0].native,((3,7),(4,3),(13,2),(312,1)))
        self.assertEqual(self.rewrite(out),out)
    def test_local_ghost_ball_remains_native(self):
        raw=self.synthetic('balls',[(2,4),(4,10)])
        l=replace(self.ledger,buckets=((PROFILE.name,capture(self.rom,raw)[1]),))
        out=self.rewrite(raw,l)
        self.assertEqual(slots(self.rom,out)[3]['balls'][:3],((2,4),(4,3),(3,7)))
        self.assertEqual(raw[self.s[1]+0x430:self.s[1]+0x434],out[self.s[1]+0x430:self.s[1]+0x434])
        self.assertNotIn((2,4),project(stage_depart(self.rom,out,l,2,self.fr),self.fr)[0].native)
    def test_tm_and_candy_regional(self):
        with self.assertRaises(ValueError):native(self.rom,self.synthetic('machines',[(307,1)]))
        keys=[(i,q) for i,q in self.arrays['key'] if i]+[(364,1)]
        raw=self.synthetic('machines',[(307,1)],self.synthetic('key',keys))
        shared,local=capture(self.rom,raw)
        self.assertIn(('machines',307,1),local)
        l=replace(self.ledger,buckets=((PROFILE.name,local),))
        out=self.rewrite(raw,l)
        self.assertEqual(slots(self.rom,out)[3]['machines'],slots(self.rom,raw)[3]['machines'])
        self.assertIn(('machines',307,1),dict(stage_depart(self.rom,out,l,2,self.fr).buckets)[PROFILE.name])
        self.assertIn(('key',68,1),local)
    def test_fail_closed(self):
        for kw in ({'expected_sha':'0'*64},{'expected_save_generation':self.g+1}):
            with self.assertRaises(ValueError):self.rewrite(**kw)
        with self.assertRaises(ValueError):self.rewrite(ledger=replace(self.ledger,active='firered'))
        with self.assertRaises(ValueError):self.rewrite(ledger=replace(self.ledger,buckets=()))
        with self.assertRaises(ValueError):self.rewrite(ledger=replace(self.ledger,shared=(('item:POKE_BALL','single-use',100),)))
        with self.assertRaises(ValueError):native(self.rom[:-1],self.raw)
        with self.assertRaises(ValueError):native(self.rom,self.synthetic('balls',[(4,1),(4,1)]))
        with self.assertRaises(ValueError):native(self.rom,self.synthetic('balls',[(13,1)]))
        with self.assertRaises(ValueError):native(self.rom,self.synthetic('balls',[(0,0),(4,1)]))
        with self.assertRaises(ValueError):stage_depart(self.rom,self.raw,self.ledger,1,self.fr)
    def test_actual_native_toss_save(self):
        p=os.environ.get('XGBA_GHOST_BAG_NATIVE_AFTER')
        if not p:self.skipTest('exact actual controller-driven Save absent')
        out=Path(p).read_bytes();self.assertEqual(native(self.rom,out)[0],self.g+1)
        self.assertEqual(capture(self.rom,out),((('item:GREAT_BALL','single-use',7),('item:POKE_BALL','single-use',2)),self.original[1]))
        a=stage_depart(self.rom,out,self.ledger,2,self.fr)
        self.assertEqual(a.shared,(('item:GREAT_BALL','single-use',7),('item:POKE_BALL','single-use',2),('item:POTION','single-use',2),('tm:THUNDERBOLT','single-use',1)))
if __name__=='__main__':unittest.main()
