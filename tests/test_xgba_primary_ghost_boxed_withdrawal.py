"""Actual R156 primary cross-world PC receipt, optional exact private fixture."""
import gzip,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_primary_ghost_boxed_withdrawal import *
from xgba_primary_ghost_boxed_fixture import load_fixture

@unittest.skipUnless(os.getenv('XGBA_R156_PROOF'),'exact private R156 native receipts required')
class PrimaryNativeCrossWorldPc(unittest.TestCase):
    def test_actual_travel_and_withdrawal(self):
        d=Path(os.environ['XGBA_R156_PROOF'])
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'owner.json'
            old,new,before,saved,stable,review=load_fixture(path)
            sha=new.ordinary_portal(old,before,saved,stable,review)
            self.assertEqual(sha,'2d5e00b299eb377a2b5e8185df8a6990af8c66c1c5fc15467d4e6bb6a9f851a4')
            live=d/'live2'
            raw={k:(live/(k+'.bin')).read_bytes() for k in ('gg-boarded','rr-boarded','hns-request','gg-frozen','rr-frozen')}
            oam={'hns-request':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
            staged=(live/'gg-staged.bin').read_bytes()
            with self.assertRaises(ValueError):new.publish_primary_ghost(raw,oam,bytes(len(staged)))
            self.assertEqual(new.recover_joint()[2],sha)
            self.assertEqual(new.publish_primary_ghost(raw,oam,staged),ARRIVAL_OWNER)
            s,fl,sha,bag=new.recover_joint()
            mon=next(e for e in s.entries if e.identity==SPIRITILE_UID)
            self.assertEqual((mon.position,u16(mon.canonical,86),s.generation),(Logical('box',0),14,66))
            self.assertEqual((live/'hns-departure.bin').read_bytes(),(live/'hns-after.bin').read_bytes())
            self.assertEqual(raw['rr-frozen'],(live/'rr-after.bin').read_bytes())
            receipts=tuple((live/(k+'.bin')).read_bytes() for k in ('gg-arrival','withdrawal-live','saved','complete-save','complete-stable','final-field'))+((d/'cold/cold.bin').read_bytes(),)
            cart=new.carts[GG];n=read(new.profiles[GG].native,cart.original,flash(receipts[-1]))
            final=PrimaryGhostBoxedWithdrawal.from_native(new,n.party)
            original=path.read_bytes()
            with self.assertRaises(ValueError):final.ordinary_withdraw(new,*receipts[:-1],bytes(len(receipts[-1])))
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):final.ordinary_withdraw(new,*receipts)
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(final.ordinary_withdraw(new,*receipts),'eb6f6e494a61c7ad2e9c26698a51b70e3e1b4c7cc1306915e328c6af8c0fb2ff')
            result,fl2,_,bag2=final.recover_joint()
            mon=next(e for e in result.entries if e.identity==SPIRITILE_UID)
            self.assertEqual((mon.position,u16(mon.canonical,86),mon.revision,result.generation),(Logical('party',2),19,5,67))
            self.assertEqual((fl2[RR],fl2[HNS],bag2.shared,bag2.buckets),(fl[RR],fl[HNS],bag.shared,bag.buckets))
            self.assertEqual(next(e for e in result.entries if e.identity==ROWLET),next(e for e in s.entries if e.identity==ROWLET))
if __name__=='__main__':unittest.main()
