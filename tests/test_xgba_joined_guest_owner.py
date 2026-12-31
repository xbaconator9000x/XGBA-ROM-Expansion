"""Exact private R181 native receipt acceptance, plus fail-closed tests."""
import sys,os,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_joined_guest_owner import *
class ReceiptTests(unittest.TestCase):
 def test_invalid_owner(self):
  with self.assertRaises(Exception):verify_owner(b'{}')
 def test_exclusive(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'owner.json';stage_files(p,b'old',b'candidate')
   with self.assertRaises(FileExistsError):stage_files(p,b'new',b'other')
   self.assertEqual(p.read_bytes(),b'old')
 @unittest.skipUnless(os.getenv('XGBA_R181_ROOT'),'private exact receipt fixture unavailable')
 def test_join_and_native_save(self):
  root=Path(os.environ['XGBA_R181_ROOT']);r=root/'xgba-ub-od-codec-private/joined-fr'
  hd=(root/'xgba-r171-private/Pokémon Heart and Soul (v2.0.6).gba').read_bytes()
  fd=(root/'xgba-r171-private/1636 - Pokemon Fire Red (U)(Squirrels) (1).gba').read_bytes()
  rt=(root/'xgba-missing-worlds-recovery/firered-present.gba').read_bytes()
  b=lambda f:(r/f).read_bytes()
  old,new,img=prepare(hd,fd,rt,tuple(b(f+'.bin') for f in ('hns-cold','hns-healed','hns-save2-stable','hns-request')),b('fr-frozen.bin'))
  self.assertEqual((old,new,img),(b('owner-before.receipt'),b('owner-next.receipt'),b('fr-staged.bin')))
  self.assertEqual(b('hns-departure.bin'),b('hns-after.bin'))
  args=tuple(b(f+'.bin') for f in ('fr-arrival','fr-final-saved','fr-final-cold','hns-after'))+(fd,)
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'owner.json';stage_files(p,old,new)
   with self.assertRaises(Exception):publish(p,old,new,img,b'bad')
   self.assertEqual(p.read_bytes(),old)
   with patch('xgba_joined_guest_owner.os.replace',side_effect=OSError('test')):
    with self.assertRaises(OSError):publish(p,old,new,img,img)
   self.assertEqual(p.read_bytes(),old)
   publish(p,old,new,img,img)
   with self.assertRaises(Exception):finish_native_save(p,new,*args[:2],bytes(len(args[2])),*args[3:])
   self.assertEqual(p.read_bytes(),new)
   with patch('xgba_joined_guest_owner.os.replace',side_effect=OSError('test')):
    with self.assertRaises(OSError):finish_native_save(p,new,*args)
   self.assertEqual(p.read_bytes(),new)
   p.with_suffix('.saved').unlink()
   self.assertEqual(finish_native_save(p,new,*args),'2bf1d8d1b08bbef5519317a03dabe7ff9f60ef46438b4b0c0e2821a006a78708')
   self.assertEqual(p.read_bytes(),b('owner-final.receipt'))
if __name__=='__main__':unittest.main()
