import os,unittest
from pathlib import Path
from dataclasses import replace
from sidecar_pc import *
from xgba_tardis_hoenn_roster import read_roster
from xgba_tardis_party import unpack_record,pack_record,put32
@unittest.skipUnless(os.environ.get("XGBA_PC_WITNESS_PRIVATE"),"requires prior exact private native PC fixtures")
class Test(unittest.TestCase):
 def setUp(self):
  self.dir=Path(os.environ['XGBA_PC_WITNESS_PRIVATE'])
  self.r=read_roster((self.dir/'violet-deposited.sav').read_bytes(),'hns')
  self.pc=from_native(self.r)
 def test_actual_native_deposit_withdraw(self):
  # Existing native acceptance prior to sidecar page reference.
  p=page(self.pc,0)
  q=reconcile(self.pc,p,p.native,next_campaign='ee')
  ep=page(q,0)
  actual=read_roster((self.dir/'ee-withdrawn.sav').read_bytes(),'ee')
  final=reconcile(q,ep,actual,next_campaign='hns')
  self.assertEqual(page(final,0).native,read_roster((self.dir/'violet-withdrawn.sav').read_bytes(),'hns'))
  self.assertEqual(len(validate(final)),9)
 def test_hidden_pages(self):
  # Move an existing boxed identity to last slot; no extra fake ownership.
  slots=list(self.pc.slots); moved=slots[1];self.assertNotEqual(moved,EMPTY)
  slots[1]=EMPTY;slots[-1]=moved
  base=replace(self.pc,slots=tuple(slots))
  pr=page(base,0);later=reconcile(base,pr,pr.native,next_campaign='ee')
  self.assertEqual(later.slots[-1],moved)
  remote=page(later,4)
  self.assertEqual(remote.native.boxes[-1]!=EMPTY,True)
  result=reconcile(later,remote,remote.native,next_campaign='hns')
  self.assertEqual(result.slots,base.slots)
  self.assertEqual(len(validate(result)),9)
 def test_replay(self):
  a=page(self.pc,0);n=reconcile(self.pc,a,a.native,next_campaign='ee')
  with self.assertRaises(ValueError):reconcile(n,a,a.native)
 def test_delete(self):
  a=page(self.pc,0);bad=Roster(a.native.party[:-1],a.native.boxes)
  with self.assertRaises(ValueError):reconcile(self.pc,a,bad)
 def test_duplicate(self):
  slots=list(self.pc.slots);slots[-1]=slots[1]
  with self.assertRaises(ValueError):validate(replace(self.pc,slots=tuple(slots)))
if __name__=='__main__':unittest.main()
