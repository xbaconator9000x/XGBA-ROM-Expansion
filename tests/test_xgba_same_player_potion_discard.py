"""Validate captured R136 ordinary Toss, native RR transfer and cold receipt."""
import os,ctypes,json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_same_player_potion_discard import *
import test_xgba_three_resident_prepared as fixture

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R136_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),
                     'private exact native discard evidence')
class NativeDiscard(unittest.TestCase):
    def test_real_discard_return_and_negative_guards(self):
        f=fixture.PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R136_LIVE']);discard=base/'r136-potion-live'
        prior=base/'XGBA-R135-native-potion-continuity-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('discard-owner.json');path.write_bytes(original);path.chmod(0o600)
        oldbag=json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']
        retired=tuple(tuple(x) for x in dict(oldbag['buckets'])[GG])
        owner=DiscardOwner(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        before,fl,sha,bag=owner.recover_joint()
        self.assertEqual((sha,before.generation,bag.shared),(R135,29,POTION))
        saved,stable,cold=((discard/n).read_bytes() for n in ('saved.bin','stable.bin','cold/cold.bin'))
        with self.assertRaises(ValueError):owner.register_discard(saved,stable,bytes(len(cold)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):owner.register_discard(saved,stable,cold)
        self.assertEqual(path.read_bytes(),original)
        receipt=owner.register_discard(saved,stable,cold)
        self.assertEqual(receipt,'548e4b66d89d2a42cb0a6a3563afc424218e907b82ed3036c71e100ad119e70d')
        with self.assertRaises(ValueError):owner.register_discard(saved,stable,cold)
        s,fs,sha,b=owner.recover_joint()
        self.assertEqual((s.generation,s.active,b.shared,b.buckets),(30,HNS,(),bag.buckets))
        self.assertEqual((s.entries,fs[RR],fs[GG]),(before.entries,fl[RR],fl[GG]))
        def snap(name):return (live/(name+'.bin')).read_bytes()
        raw={k:snap(k) for k in ('hns-request','rr-boarded','rr-frozen','gg-boarded','gg-frozen')}
        oam={'hns-request':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
        wrong=dict(raw);wrong['gg-frozen']=wrong['rr-frozen']
        with self.assertRaises(ValueError):owner.prepare_rr_discard(wrong,oam)
        candidate=owner.prepare_rr_discard(raw,oam)[-1];self.assertEqual(candidate,snap('rr-staged'))
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        source=p/'guard.c';libpath=p/'guard.so'
        source.write_text('#include "xgba_pc_joint_guard.h"\n'
                          'bool check(unsigned p,const uint8_t*a,const uint8_t*b,size_t n){return xgba_pc_joint_guard_portal(p,a,b,n);}\n')
        subprocess.run(['cc','-shared','-fPIC','-O2','-I',str(Path(__file__).resolve().parents[1]/'integration/mgba'),str(source),'-o',str(libpath)],check=True)
        lib=ctypes.CDLL(str(libpath));guard=lib.check;guard.argtypes=[ctypes.c_uint,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];guard.restype=ctypes.c_bool
        self.assertTrue(guard(1,raw['rr-frozen'],candidate,len(candidate)))
        sb=struct.unpack_from('<I',raw['rr-frozen'],RAM+0x5008)[0]-0x02000000
        for at in (0x100,0x370b8,RAM+0x30f0,RAM+0x5010,RAM+IWRAM+0x18000,len(candidate)-1,sb+0x430):
            altered=bytearray(candidate);altered[at]^=1
            self.assertFalse(guard(1,raw['rr-frozen'],bytes(altered),len(candidate)),hex(at))
        with self.assertRaises(ValueError):owner.publish_rr_discard(raw,oam,bytes(len(candidate)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):owner.publish_rr_discard(raw,oam,candidate)
        self.assertEqual(owner.recover_joint()[2],sha)
        receipt=owner.publish_rr_discard(raw,oam,candidate)
        self.assertEqual(receipt,'8ca5042a8ca94f7317be9b524204f94254ed01426a029a40c48e38ef0ea37f0f')
        receipt=owner.ordinary_rr_discard_save(snap('saved'),snap('stable'))
        self.assertEqual(receipt,'665d8064b39ef1764e03a607d23ea0f616bcbc32e7d02d246e5f5da59114a8b5')
        self.assertEqual(owner.verify_cold_rr_discard((live/'cold/cold.bin').read_bytes())['snapshot'],
                         'b721dbc0b321193cd24c178c8ab7da1f0a3b1ad1439bcdd86b6fcee20f32a65a')
        final,fp,_,b=owner.recover_joint()
        self.assertEqual((final.entries,b.shared,b.buckets),(s.entries,(),bag.buckets))
        self.assertEqual((fp[HNS],fp[GG]),(fs[HNS],fs[GG]))
        for w in (RR,GG,HNS):verify_same(t,capture(w,owner.carts[w].original,fp[w]))
        self.assertEqual(prior.read_bytes(),original)

if __name__=='__main__':unittest.main()
