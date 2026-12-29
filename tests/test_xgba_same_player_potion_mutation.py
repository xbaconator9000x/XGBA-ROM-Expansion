"""Exact actual native item acquisition, friendship translation and travel."""
import os,unittest,ctypes,tempfile,subprocess,json
from pathlib import Path
from unittest.mock import patch
from xgba_same_player_potion_mutation import *
import test_xgba_three_resident_prepared as fixture

@unittest.skipUnless(os.getenv('XGBA_R135_LIVE') and os.getenv('XGBA_R130_ROOT') and os.getenv('XGBA_R128_PAIR') and os.getenv('XGBA_R128_INPUTS') and os.getenv('XGBA_R128_OWNER'),'private exact native Potion evidence')
class PotionNative(unittest.TestCase):
    def test_native_mutation_migration_combined_guard_transfer_and_cold(self):
        f=fixture.PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R135_LIVE']);mut=base/'r134-mutation-live'
        prior=base/'XGBA-R134-three-native-circuit-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('potion-owner.json');path.write_bytes(original);path.chmod(0o600)
        oldbag=json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']
        retired=tuple(tuple(x) for x in dict(oldbag['buckets'])[GG]);old=ThreeOwner(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        before,fl,_,bag=old.recover_joint();owner=PotionOwner(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        self.assertEqual(owner.identity['binding_sha'],'0764a3d920e3a1be72552535f1bb68de7b206fe178c71d8a3bf4721aa6464f60')
        b0=next(b for b in old.bindings if b.identity==QUILAVA);b1=next(b for b in owner.bindings if b.identity==QUILAVA)
        self.assertEqual(b0.revisions[:FRIEND_REV],b1.revisions[:FRIEND_REV])
        self.assertEqual(b0.revisions[FRIEND_REV+1:],b1.revisions[FRIEND_REV+1:])
        self.assertEqual(b0.revision(FRIEND_REV).views,b1.revision(FRIEND_REV).views[:-1])
        saved,stable_save,cold=((mut/k).read_bytes() for k in ('saved.bin','stable.bin','cold.bin'))
        with self.assertRaises(ValueError):owner.register_native_potion(old,saved,stable_save,bytes(len(cold)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before rename')):
            with self.assertRaises(OSError):owner.register_native_potion(old,saved,stable_save,cold)
        self.assertEqual(path.read_bytes(),original)
        receipt=owner.register_native_potion(old,saved,stable_save,cold)
        self.assertEqual(receipt,'727aa1735eb4cd3cd0a514c99cbab466a03b483ebf950d87e9d3c374c2f55b45')
        with self.assertRaises(ValueError):old.recover_joint()
        st,fs,_,b=owner.recover_joint()
        self.assertEqual(b.shared,POTION);self.assertEqual((fs[GG],fs[HNS]),(fl[GG],fl[HNS]))
        self.assertEqual(tuple((x.identity,x.revision) for x in st.entries),((QUILAVA,196),(ROWLET,0)))
        def snap(k):return (live/(k+'.bin')).read_bytes()
        raw={'rr-request':snap('source-request-0'),'hns-frozen':snap('target-frozen-0'),'hns-boarded':snap('hns-boarded'),
             'gg-frozen':snap('other-frozen-0'),'gg-boarded':snap('gg-boarded')}
        oam={'hns-boarded':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
        candidate=owner.prepare_hns_potion(raw,oam)[-1];self.assertEqual(candidate,snap('target-staged-0'))
        # Independent guard executed by actual native host, with negative
        # byte mutation probes against that exact nonempty target evidence.
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);libpath=Path(tmp.name)/'guard.so'
        subprocess.run(['cc','-shared','-fPIC','-O2',str(Path(__file__).with_name('xgba_hns_joint_guard_probe.c')),'-o',str(libpath)],check=True)
        lib=ctypes.CDLL(str(libpath));fn=lib.check_joint;fn.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];fn.restype=ctypes.c_bool
        target=raw['hns-frozen'];self.assertTrue(fn(target,candidate,len(target)))
        sb=struct.unpack_from('<I',target,RAM+0x41d8)[0]-0x02000000
        for off in (sb+0xe28+2,sb+0x914,0x34764+4,RAM+0x41d4,len(target)-1):
            tamper=bytearray(candidate);tamper[off]^=1
            self.assertFalse(fn(target,bytes(tamper),len(target)))
        receipt=owner.publish_hns_potion(raw,oam,snap('target-staged-0'))
        self.assertEqual(receipt,'4c842c6d0194c5142bbb564e74e36c8af4b9a38bed4d07bd6df025f6643b03af')
        receipt=owner.ordinary_hns_potion_save(snap('saved'),snap('stable'))
        self.assertEqual(receipt,'dd640fd9d3c0fce2db220f35f7a53447c600f08fcfebc99e625bbf11de2bf201')
        self.assertEqual(owner.verify_cold_hns_potion((live/'cold-hns/cold.bin').read_bytes())['snapshot'],
                         'c807135a4a280c0991956dfe6e35ade54878766369dd14dda627b0a348122588')
        final,fs,_,b=owner.recover_joint();self.assertEqual(final.entries,st.entries)
        self.assertEqual(b.shared,POTION);self.assertEqual(dict(b.buckets)[HNS],LOCAL)
        self.assertEqual(fs[RR],flash(saved));self.assertEqual(fs[GG],fl[GG])
        for w in (RR,GG,HNS):verify_same(t,capture(w,owner.carts[w].original,fs[w]))
        self.assertEqual(prior.read_bytes(),original)

if __name__=='__main__':unittest.main()
