import unittest
from regional_bag import *
from xgba_tardis_machine_bag import load_profiles
class Test(unittest.TestCase):
 def setUp(self):
  self.p=load_profiles()
  self.j=self.p['johto'];self.k=self.p['firered'];self.h=self.p['hoenn']
 def base(self):
  # raw 689 means different HMs; unsupported native IDs remain local, not guessed.
  return RegionalLedger((('item:POTION','single-use',2),('tm:THUNDERBOLT','single-use',1),('tm:ROOST','single-use',1)),(('johto',(('key',65000,1),('tm',689,1))),('hoenn',(('tm',689,1),))), 'johto',1)
 def test_round_trip(self):
  l=self.base();p,local=project(l,self.j); self.assertEqual(local,(('key',65000,1),('tm',689,1)))
  self.assertIn((605,1),p.native); self.assertIn((632,1),p.native)
  # Native Johto consumes one Potion; keeps both machines and unique local items.
  n=depart(l,self.j,[('items',28,1),('tm',605,1),('tm',632,1),*local],1,self.h)
  p,loc=project(n,self.h);self.assertIn((605,1),p.native);self.assertEqual(loc,(('tm',689,1),));self.assertIn(('tm:ROOST','single-use',1),p.escrow)
  # Native Hoenn consumes Thunderbolt; an unknown local item stays with Hoenn.
  t=depart(n,self.h,[('items',28,1),('tm',689,1),('key',64999,2)],2,self.k)
  p,loc=project(t,self.k);self.assertEqual(p.native,((13,1),));self.assertEqual(loc,())
  # Kanto uses remaining Potion; Roost still escrowed. Johto gets its own TM + local.
  r=depart(t,self.k,[],3,self.j);p,loc=project(r,self.j)
  self.assertEqual(p.native,((632,1),));self.assertEqual(loc,local)
  self.assertEqual(dict(r.buckets)['hoenn'],(('key',64999,2),('tm',689,1)))
 def test_stale(self):
  with self.assertRaises(ValueError):depart(self.base(),self.j,[],0,self.h)
 def test_duplicate(self):
  with self.assertRaises(ValueError):partition(self.j,[('items',28,1),('tm',28,1)])
 def test_unknown_not_cross(self):
  l=self.base();p,loc=project(l,self.k);self.assertNotIn(65000,[i for i,_ in p.native]);self.assertEqual(loc,())
 def test_local_wrong(self):
  with self.assertRaises(ValueError):project(RegionalLedger((),(('johto',(('items',28,1),)),),'johto',1),self.j)
if __name__=='__main__':unittest.main()
