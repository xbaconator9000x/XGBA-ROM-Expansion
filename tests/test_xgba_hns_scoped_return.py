"""Replay the actual exact R132 native receipt through private owner CAS."""
import os,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_hns_scoped_return import *
import test_xgba_three_resident_prepared as fixture

@unittest.skipUnless(os.getenv('XGBA_R132_LIVE') and os.getenv('XGBA_R130_ROOT') and os.getenv('XGBA_R128_PAIR') and os.getenv('XGBA_R128_INPUTS') and os.getenv('XGBA_R128_OWNER'),'exact private return evidence')
class ReturnNative(unittest.TestCase):
    def test_return_cas_normal_save_cold_and_same_host_readmission(self):
        f=fixture.PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R132_LIVE'])
        prior=base/'XGBA-R131-scoped-native-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('return-owner.json');path.write_bytes(original);path.chmod(0o600)
        old=ScopedOwner(path,f.extended,tuple(f.owner.carts.values()),t)
        owner=ReturnOwner(path,f.extended,tuple(f.owner.carts.values()),t)
        h=owner.register_return(old)
        self.assertEqual(h,'abd78bd181c6e027be4bd45634b17e8edfcd71bca8b8ba6d2f39b54e4a7cd38b')
        with self.assertRaises(ValueError):old.recover_joint()
        raw={k:(live/(k+'.bin')).read_bytes() for k in ('hns-request','rr-boarded','rr-frozen','gg-before','gg-frozen')}
        oam={'hns-request':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
        stage=(live/'rr-staged.bin').read_bytes()
        corrupt=dict(raw);corrupt['gg-frozen']=bytes(len(raw['gg-frozen']))
        with self.assertRaises(ValueError):owner.prepare_return(corrupt,oam)
        self.assertEqual(owner.prepare_return(raw,oam)[-1],stage)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):owner.publish_return(raw,oam,stage)
        self.assertEqual(owner.recover_joint()[2],h)
        receipt=owner.publish_return(raw,oam,stage)
        self.assertEqual(receipt,'3bc9bd384a8e0b95d0ed831e1c9641f0f19246d205d2bf5e42c177e2627b6ff4')
        saved=(live/'saved.bin').read_bytes();stable=(live/'stable.bin').read_bytes()
        with self.assertRaises(ValueError):owner.ordinary_rr_save((live/'rr-arrival.bin').read_bytes(),stable)
        receipt=owner.ordinary_rr_save(saved,stable)
        self.assertEqual(receipt,'dfcd8cc59bd43490b6066aa7c4d8aa9e0e53992eba118185fae597940823c955')
        self.assertEqual(owner.verify_cold_rr((live/'cold.bin').read_bytes())['snapshot'],'8c5e6bc1b9e36ce3d7671750f213ece11e6664d93bb58192b2209d36e93f4e18')
        s,fl,_,bag=owner.recover_joint();n=read(owner.profiles[RR].native,owner.carts[RR].original,fl[RR])
        self.assertEqual((uid(n.party[0]),same_owner(t,n.party[0])),('16c5ee1caeb583ce',True))
        self.assertEqual((n.boxed[0][0],uid(n.boxed[0][1]),same_owner(t,n.boxed[0][1])),(1,'e9b1efe2169d8aa7',False))
        self.assertEqual(dict(bag.buckets)[HNS],LOCAL)
        self.assertEqual(digest(fl[HNS]),HNS_SAVE)
        self.assertEqual((live/'hns-departure.bin').read_bytes(),(live/'hns-after.bin').read_bytes())
        self.assertEqual((live/'hns-departure.bin').read_bytes(),(live/'hns-readmit-frozen.bin').read_bytes())
        self.assertEqual((live/'gg-before.bin').read_bytes(),(live/'gg-after.bin').read_bytes())
        self.assertEqual(prior.read_bytes(),original)

if __name__=='__main__':unittest.main()
