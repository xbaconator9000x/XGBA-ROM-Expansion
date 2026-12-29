"""R139 readback, real three-resident RR transfer, and refusal conditions."""
import ctypes,json,os,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_chikorita_rr_review import *
from test_xgba_three_resident_prepared import PreparedThree

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R139_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private R139 exact native witness')
class ReviewRR(unittest.TestCase):
    def test_catalogue_native_readback_transfer_and_cold(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R139_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'XGBA-R138-native-potion-heal-owner-private.json';initial=prior.read_bytes()
        path=f.path.with_name('rr-view-owner.json');path.write_bytes(initial);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        c,r,g=(f.owner.carts[w] for w in (HNS,RR,GG));p=f.owner.profiles[HNS].native
        card=read(p,c.original,(base/'r138-live/saved.private.sav').read_bytes()).party[1]
        damage=read(p,c.original,(base/'r138-live/damaged.private.sav').read_bytes()).party[1]
        old=NativeHealOwner(*args,card,damage);new=VerifiedRROwner(*args,card,damage)
        s,fl,sha,bag=old.recover_joint()
        self.assertEqual((sha,s.generation,s.active),(R138,36,HNS))
        candidate,cat=rr_candidate(c.original,r.original,g.original,r.selector,card)
        self.assertEqual((digest(candidate),cat['rr_growl_native_pp'],cat['rr_growl_mounted_pp'],cat['ghost_projection']),(RR_CARD,15,40,False))
        altered=bytearray(r.selector);altered[0x11521d0+829*12+4]=15
        with self.assertRaises(ValueError):rr_candidate(c.original,r.original,g.original,altered,card)
        del altered
        with self.assertRaises(ValueError):rr_candidate(c.original,r.original,g.original,r.selector,damage)
        a=base/'r139-hns';b=base/'r139-review'
        vals=tuple((a/n).read_bytes() for n in ('saved.bin','stable.bin'))+tuple((b/n).read_bytes() for n in ('stable.bin','cold.bin'))
        bad=list(vals);bad[-1]=bytes(len(bad[-1]))
        with self.assertRaises(ValueError):new.register_portal(old,*bad)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_portal(old,*vals)
        self.assertEqual(path.read_bytes(),initial)
        self.assertEqual(new.register_portal(old,*vals),'a366c651c914cdba681310358b57840f5151811f0b4d87feb64581ec45ee6e07')
        ps,pf,ph,pb=new.recover_joint()
        self.assertEqual((ps.entries,pf[RR],pf[GG],pb.shared,pb.buckets),(s.entries,fl[RR],fl[GG],(),bag.buckets))
        with self.assertRaises(ValueError):make(GG,ps.generation,ps.boxes,ps.entries,new.bindings,ps.caches)
        def snap(n):return (live/(n+'.bin')).read_bytes()
        raw={k:snap(k) for k in ('hns-request','rr-boarded','rr-frozen','gg-boarded','gg-frozen')}
        oam={'hns-request':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
        wrong=dict(raw);wrong['gg-frozen']=wrong['rr-frozen']
        with self.assertRaises(ValueError):new.prepare_rr(wrong,oam)
        staged=new.prepare_rr(raw,oam)[-1];self.assertEqual(staged,snap('rr-staged'))
        # Exact real native target bytes pass the same C guard as the live host.
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        source=p/'guard.c';libpath=p/'guard.so'
        source.write_text('#include "xgba_pc_joint_guard.h"\n'
                          'bool check(const uint8_t*a,const uint8_t*b,size_t n){return xgba_pc_joint_guard_portal(1,a,b,n);}\n')
        subprocess.run(['cc','-shared','-fPIC','-O2','-I',str(Path(__file__).resolve().parents[1]/'integration/mgba'),str(source),'-o',str(libpath)],check=True)
        lib=ctypes.CDLL(str(libpath));guard=lib.check;guard.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];guard.restype=ctypes.c_bool
        self.assertTrue(guard(raw['rr-frozen'],staged,len(staged)))
        for at in (0x100,0x370b8,RAM+0x30f0,RAM+0x5010,RAM+IWRAM+0x18000,len(staged)-1):
            altered=bytearray(staged);altered[at]^=1
            self.assertFalse(guard(raw['rr-frozen'],bytes(altered),len(staged)),hex(at))
        with self.assertRaises(ValueError):new.publish_rr(raw,oam,bytes(len(staged)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.publish_rr(raw,oam,staged)
        self.assertEqual(new.recover_joint()[2],ph)
        self.assertEqual(new.publish_rr(raw,oam,staged),'90399658bbc4373d9e01230caa298095f7a3813f39c700db2fb5f2b74f252b40')
        self.assertEqual(new.ordinary_rr_save(snap('saved'),snap('stable')),'d86f82f4ddebffea728712d411e94cca5fde3e6ba739bf987712a22bd004ea1b')
        self.assertEqual(new.verify_cold_rr((live/'cold/cold.bin').read_bytes())['snapshot'],'1f4a8fd67005ec29868690d3c63a40d037b295852f3d6e0a8303e5e17d7cce31')
        end,ef,_,eb=new.recover_joint()
        self.assertEqual((end.generation,end.active,end.entries,ef[HNS],ef[GG],eb.shared,eb.buckets),(39,RR,s.entries,pf[HNS],pf[GG],(),bag.buckets))
        # H&S canonical view is still the original exact 135 XP card, no
        # back travel claimed. RR view's 134 XP is a native level threshold.
        self.assertEqual(u32(unpack_record(card)[2]['G'],4),135)
        self.assertEqual(u32(candidate,36),134)
        self.assertEqual(new.starter.revision(2).view(HNS).parties[0],card)
        self.assertEqual(new.starter.revision(2).view(RR).parties[0],candidate)
        for world in (HNS,RR,GG):verify_same(t,capture(world,new.carts[world].original,ef[world]))
        with self.assertRaises(ValueError):make(GG,end.generation,end.boxes,end.entries,new.bindings,end.caches)
        with self.assertRaises(ValueError):new.ordinary_rr_save(snap('saved'),snap('stable'))
        self.assertEqual(prior.read_bytes(),initial)
if __name__=='__main__':unittest.main()
