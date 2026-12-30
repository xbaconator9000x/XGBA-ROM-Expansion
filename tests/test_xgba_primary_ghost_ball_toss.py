"""R157 native primary Ghost bag mutation, private exact receipt regression."""
import gzip,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_primary_ghost_ball_toss import *
from xgba_primary_ghost_boxed_fixture import load_fixture
import xgba_tardis_hns_bag as hns_bag

def recover_r156(path,proof):
    old,transfer,*_=load_fixture(path)
    native=proof/'cold/cold.bin'
    c=transfer.carts[GG]
    n=read(transfer.profiles[GG].native,c.original,flash(native.read_bytes()))
    owner=PrimaryGhostBoxedWithdrawal.from_native(transfer,n.party)
    raw=gzip.decompress((proof/'owner67.json.gz').read_bytes())
    require(digest(raw)==GEN67,'exact private primary gen67 required')
    path.write_bytes(raw);path.chmod(0o600)
    owner.recover_joint()
    return owner

@unittest.skipUnless(os.getenv('XGBA_R157_PROOF') and os.getenv('XGBA_R156_PROOF'),'exact private native receipts required')
class NativePrimaryGhostBag(unittest.TestCase):
    def test_native_ball_toss(self):
        d=Path(os.environ['XGBA_R157_PROOF']);prior=Path(os.environ['XGBA_R156_PROOF'])
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'owner.json';old=recover_r156(path,prior)
            s,fl,sha,bag=old.recover_joint();new=PrimaryGhostBallToss.from_previous(old)
            values=tuple((d/n).read_bytes() for n in ('field-before.bin','tossed-field.bin','partial.bin','completed.bin','stable.bin','cold.bin'))
            original=path.read_bytes()
            with self.assertRaises(ValueError):new.ordinary_toss(old,*values[:-1],bytes(len(values[-1])))
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):new.ordinary_toss(old,*values)
            self.assertEqual(path.read_bytes(),original)
            committed=new.ordinary_toss(old,*values);self.assertEqual(committed,GEN68)
            after,fl2,sha2,bag2=new.recover_joint();self.assertEqual(sha2,committed)
            self.assertEqual((after.generation,after.entries,bag2.shared),(68,s.entries,BALLS_NINE));self.assertEqual(bag2.buckets,bag.buckets)
            self.assertEqual((fl2[RR],fl2[HNS]),(fl[RR],fl[HNS]))
            # Read-only planning against the exact dormant mirrors, not a
            # native departure or a supported destination Pokémon projection.
            for world,adapter in ((HNS,hns_bag),(RR,region(RR))):
                cart=new.carts[world];p=new.profiles[world].native
                before=read(p,cart.original,fl2[world])
                self.assertEqual(adapter.capture(cart.original,before.flash)[0],BALL_REWARD)
                planned=adapter.rewrite(cart.original,before.flash,replace(bag2,active=world),
                                        expected_sha=digest(before.flash),expected_save_generation=before.generation,compact_shared=True)
                after=read(p,cart.original,planned)
                self.assertEqual(adapter.capture(cart.original,planned),(BALLS_NINE,dict(bag2.buckets)[world]))
                self.assertEqual((after.generation,after.party,after.storage),(before.generation,before.party,before.storage))
            with self.assertRaises(ValueError):new.ordinary_toss(old,*values)
            self.assertEqual(new.recover_joint()[2],sha2)
            print('R157 exact successor',sha2,flush=True)
            (d/'owner68.json').write_bytes(path.read_bytes());(d/'owner68.json').chmod(0o600)
if __name__=='__main__':unittest.main()
