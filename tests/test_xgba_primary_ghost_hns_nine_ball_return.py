"""R159 native primary return: exact private inputs and complete real receipts."""
import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_xgba_primary_ghost_ball_toss import recover_r156
from xgba_primary_ghost_hns_nine_ball_return import *

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R156_PROOF','XGBA_R157_PROOF','XGBA_R158_PROOF')),'exact private native receipts required')
class NativePrimaryReturn(unittest.TestCase):
    def test_return_after_native_toss(self):
        d=Path(os.environ['XGBA_R158_PROOF']);l=d/'live';prior=Path(os.environ['XGBA_R157_PROOF'])
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'owner.json';o=PrimaryGhostBallToss.from_previous(recover_r156(path,Path(os.environ['XGBA_R156_PROOF'])))
            path.write_bytes((prior/'owner68.json').read_bytes());s,fl,sha,bag=o.recover_joint();original=path.read_bytes()
            get=lambda name:(d/name).read_bytes()
            n=PrimaryGhostHnsNineBallReturn.from_native(o,get('isolated-cold.bin'),get('isolated-cold2.bin'),get('portal-stable.bin'))
            args=((prior/'cold.bin').read_bytes(),get('portal-saved.bin'),get('portal-stable.bin'))
            with self.assertRaises(ValueError):n.ordinary_ghost_portal(o,args[0],args[1],bytes(len(args[2])))
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):n.ordinary_ghost_portal(o,*args)
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(n.ordinary_ghost_portal(o,*args),'3312dbecc9612d4b545d46afa2df6578c1bf37925351d29b03b2bbd0d4679da1')
            s69,f69,_,b69=n.recover_joint();self.assertEqual((f69[HNS],f69[RR],b69.shared,b69.buckets),(fl[HNS],fl[RR],BALLS_NINE,bag.buckets))
            raw={k:(l/(k+'.bin')).read_bytes() for k in ('gg-request','rr-frozen','rr-boarded','hns-frozen','hns-boarded')};oam=tuple((l/('hns-boarded.'+x)).read_bytes() for x in ('oam','vram'));stage=(l/'hns-staged.bin').read_bytes()
            sha69=path.read_bytes()
            with self.assertRaises(ValueError):n.publish_hns_nine_ball(raw,oam,bytes(len(stage)))
            with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
                with self.assertRaises(OSError):n.publish_hns_nine_ball(raw,oam,stage)
            self.assertEqual(path.read_bytes(),sha69)
            self.assertEqual(n.publish_hns_nine_ball(raw,oam,stage),'691d63ec0b442b1992790084dc331906fac50b325723ed9d428cb762db1137e2')
            args=tuple((l/('hns-'+k+'.bin')).read_bytes() for k in ('arrival','partial','saved','stable'))
            self.assertEqual(n.ordinary_hns_save(*args),'f66d4b88f3f6ba7025e46d4e637b74fdaed57210ab479da2b00056679df1a64a')
            sf,ff,shaf,bf=n.recover_joint();self.assertEqual((sf.generation,sf.active,bf.shared,bf.buckets),(71,HNS,BALLS_NINE,bag.buckets));self.assertEqual((ff[GG],ff[RR]),(f69[GG],fl[RR]))
            self.assertEqual(sf.entries,s69.entries)
            receipt=n.verify_hns_cold((l/'hns-cold-final.bin').read_bytes());self.assertEqual(receipt['owner'],shaf)
            with self.assertRaises(ValueError):n.ordinary_hns_save(*args)
            print('Actual native uninterrupted Ghost→H&S, nine balls, complete Save and exact cold readback',flush=True)
if __name__=='__main__':unittest.main()
