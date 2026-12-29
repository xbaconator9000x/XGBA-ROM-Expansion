"""R140 genuine sidecar move action and exact same-player return receipt."""
import ctypes,json,os,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_chikorita_growl_return import *
from test_xgba_three_resident_prepared import PreparedThree

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R140_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private R140 exact native evidence')
class GrowlReturn(unittest.TestCase):
    def test_native_mutation_return_and_refusals(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R140_LIVE']);battle=base/'r140-live'
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'XGBA-R139-native-chikorita-rr-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('growl-owner.json');path.write_bytes(original);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        h,r=(f.owner.carts[w] for w in (HNS,RR));hp,rp=(f.owner.profiles[w].native for w in (HNS,RR))
        card=read(hp,h.original,(base/'r138-live/saved.private.sav').read_bytes()).party[1]
        damage=read(hp,h.original,(base/'r138-live/damaged.private.sav').read_bytes()).party[1]
        rr_changed=read(rp,r.original,(battle/'saved.private.sav').read_bytes()).party[1]
        old=VerifiedRROwner(*args,card,damage)
        with self.assertRaises(ValueError):GrowlReturnOwner(*args,card,damage,old.rr_card)
        new=GrowlReturnOwner(*args,card,damage,rr_changed)
        s,fl,sha,bag=old.recover_joint()
        self.assertEqual((sha,s.generation,s.active,bag.shared),(R139,39,RR,()))
        v=tuple((battle/n).read_bytes() for n in ('saved.bin','stable.bin','cold/cold.bin'))
        wrong=list(v);wrong[-1]=bytes(len(wrong[-1]))
        with self.assertRaises(ValueError):new.register_growl(old,*wrong)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_growl(old,*v)
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(new.register_growl(old,*v),'22b887b022401a7eebbddf0ea907bca3cd0c691ab1fc3d68e67430cb2827866c')
        ms,mf,msha,mb=new.recover_joint()
        self.assertEqual((ms.generation,mb.shared,mb.buckets,mf[HNS],mf[GG]),(40,(),bag.buckets,fl[HNS],fl[GG]))
        self.assertEqual(next(x for x in ms.entries if x.identity==STARTER_UID).revision,3)
        def snap(n):return (live/(n+'.bin')).read_bytes()
        raw={'rr-request':snap('source-request-0'),'hns-frozen':snap('target-frozen-0'),'hns-boarded':snap('hns-boarded'),
             'gg-frozen':snap('other-frozen-0'),'gg-boarded':snap('gg-boarded')}
        oam={'hns-boarded':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
        wrong=dict(raw);wrong['gg-frozen']=wrong['hns-frozen']
        with self.assertRaises(ValueError):new.prepare_hns_growl(wrong,oam)
        candidate=new.prepare_hns_growl(raw,oam)[-1];self.assertEqual(candidate,snap('target-staged-0'))
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        source=p/'guard.c';libpath=p/'guard.so'
        source.write_text('#include "xgba_hns_joint_guard.h"\n'
                          'bool check(const uint8_t*a,const uint8_t*b,size_t n){return xgba_hns_joint_guard(a,b,n);}\n')
        subprocess.run(['cc','-shared','-fPIC','-O2','-I',str(Path(__file__).resolve().parents[1]/'integration/mgba'),str(source),'-o',str(libpath)],check=True)
        lib=ctypes.CDLL(str(libpath));guard=lib.check;guard.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];guard.restype=ctypes.c_bool
        self.assertTrue(guard(raw['hns-frozen'],candidate,len(candidate)))
        for at in (0x100,0x1780,RAM+0x41d4,RAM+0x5bd8,RAM+IWRAM+0x18000,len(candidate)-1):
            altered=bytearray(candidate);altered[at]^=1
            self.assertFalse(guard(raw['hns-frozen'],bytes(altered),len(candidate)),hex(at))
        with self.assertRaises(ValueError):new.publish_hns_growl(raw,oam,bytes(len(candidate)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.publish_hns_growl(raw,oam,candidate)
        self.assertEqual(new.recover_joint()[2],msha)
        self.assertEqual(new.publish_hns_growl(raw,oam,candidate),'229f585de5088989ea17461150b2a63048815e9fe943bb3748158dcef330ce03')
        self.assertEqual(new.ordinary_hns_growl_save(snap('saved'),snap('stable')),'55f2efa40569e721d780cb3523761c26499c4c3295e909f1f777698f1f55e627')
        self.assertEqual(new.verify_cold_hns_growl((live/'cold/cold.bin').read_bytes())['snapshot'],'0fb448cebe66510c88d024e3960610aa092f99daf054820e9e203115bd4e571a')
        end,ef,_,eb=new.recover_joint()
        self.assertEqual((end.generation,end.active,end.entries,ef[RR],ef[GG],eb.shared,eb.buckets),(42,HNS,ms.entries,mf[RR],mf[GG],(),bag.buckets))
        self.assertEqual(tuple(x for x in end.entries if x.identity!=STARTER_UID),tuple(x for x in s.entries if x.identity!=STARTER_UID))
        final=next(x for x in end.entries if x.identity==STARTER_UID)
        self.assertEqual((final.revision,digest(final.canonical)),(3,HNS_CHANGED_CARD))
        parts=unpack_record(final.canonical)[2]
        self.assertEqual((u32(parts['G'],4),parts['A'][9],u16(final.canonical,86),u16(final.canonical,88),parts['M'][1]),(135,39,15,19,63))
        self.assertEqual((u32(rr_changed,36),rr_changed[53],u16(rr_changed,86)),(134,39,15))
        for world in (HNS,RR,GG):verify_same(t,capture(world,new.carts[world].original,ef[world]))
        with self.assertRaises(ValueError):make(GG,end.generation,end.boxes,end.entries,new.bindings,end.caches)
        with self.assertRaises(ValueError):new.ordinary_hns_growl_save(snap('saved'),snap('stable'))
        self.assertEqual(prior.read_bytes(),original)
if __name__=='__main__':unittest.main()
