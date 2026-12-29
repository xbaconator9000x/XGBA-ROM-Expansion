"""R145 genuine ordinary portal walk, actual H&S transfer and cold receipt."""
import os,json,unittest,ctypes,subprocess,tempfile
from pathlib import Path
from unittest.mock import patch
from xgba_spiritle_return import *
from test_xgba_three_resident_prepared import PreparedThree

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R145_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private R145 exact native evidence required')
class SpiritleReturn(unittest.TestCase):
    def test_actual_native_spiritle_return_and_refusals(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R145_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'XGBA-R144-common-hns-spiritle-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('spiritle-return-owner.json');path.write_bytes(original);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        h,g,r=(f.owner.carts[w] for w in (HNS,GG,RR));hp,rp=(f.owner.profiles[w].native for w in (HNS,RR))
        card=read(hp,h.original,(base/'r138-live/saved.private.sav').read_bytes()).party[1]
        damage=read(hp,h.original,(base/'r138-live/damaged.private.sav').read_bytes()).party[1]
        rr_changed=read(rp,r.original,(base/'r140-live/saved.private.sav').read_bytes()).party[1]
        manifest=base/'r141-common-species/manifest.json'
        mounted,_=materialize(h.original,g.original,g.selector,manifest,'/tmp/yellow-scene-native/tools/compresSmol/compresSmol')
        a=(*args,card,damage,rr_changed,mounted,manifest);p=f.owner.profiles[GG].native
        sp=read(p,g.original,(base/'r142-starter/saved.private.sav').read_bytes()).party[2]
        n=read(p,g.original,(base/'r143-battle/saved.private.sav').read_bytes())
        origin=dict(spiritile=sp,gg_chiko_after=n.party[1],spiritle_after=n.party[2])
        hm=base/'r144-spiritle-pack/manifest.json';hmounted,_=materialize_spiritle(g.original,h.selector,hm)
        new=HnsSpiritleReturnOwner(*a,**origin,hns_mounted=hmounted,hns_manifest=hm)
        s,fl,sha,bag=new.recover_joint()
        self.assertEqual((sha,s.generation,s.active),(R144,48,GG))
        v=tuple((base/'r145-portalwalk'/n).read_bytes() for n in ('before.bin','saved.bin','stable.bin'))
        with self.assertRaises(ValueError):new.ordinary_ghost_portal_walk(v[0],v[1],bytes(len(v[2])))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.ordinary_ghost_portal_walk(*v)
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(new.ordinary_ghost_portal_walk(*v),PORTAL_OWNER)
        ms,mf,msha,mb=new.recover_joint()
        self.assertEqual((ms.generation,ms.entries,mf[RR],mf[HNS],mb.shared,mb.buckets),(49,s.entries,fl[RR],fl[HNS],BALL_REWARD,bag.buckets))
        def snap(n):return (live/(n+'.bin')).read_bytes()
        gc=snap('gg-cold')
        self.assertEqual(digest(gc),'6b39dc4f11db4bfd0e8d927c201a37cd4702258965ce23b4c206fb28028b8599')
        self.assertEqual(flash(gc),mf[GG])
        new.verify_bag_snapshot(GG,gc)
        sb,pc=struct.unpack_from('<I',gc,RAM+0x5008)[0],struct.unpack_from('<I',gc,RAM+0x5010)[0]
        gn=read(p,g.original,mf[GG])
        self.assertFalse(plan(gn,gn,Aliases(sb,pc),gc[:RAM]).changes)
        raw={k:snap(k) for k in ('gg-request','hns-boarded','hns-frozen','rr-boarded','rr-frozen')}
        oam={'hns-boarded':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
        wrong=dict(raw);wrong['rr-frozen']=wrong['hns-frozen']
        with self.assertRaises(ValueError):new.prepare_hns_spiritle(wrong,oam)
        candidate=new.prepare_hns_spiritle(raw,oam)[-1]
        self.assertEqual(candidate,snap('hns-staged'))
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);q=Path(tmp.name)
        source=q/'guard.c';libpath=q/'guard.so'
        source.write_text('#include "xgba_hns_joint_guard.h"\n'
                          'bool check(const uint8_t*a,const uint8_t*b,size_t n){return xgba_hns_joint_guard(a,b,n);}\n')
        subprocess.run(['cc','-shared','-fPIC','-O2','-I',str(Path(__file__).resolve().parents[1]/'integration/mgba'),str(source),'-o',str(libpath)],check=True)
        lib=ctypes.CDLL(str(libpath));guard=lib.check;guard.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];guard.restype=ctypes.c_bool
        self.assertTrue(guard(raw['hns-frozen'],candidate,len(candidate)))
        for at in (0x100,0x1780,RAM+0x41d4,RAM+0x5bd8,RAM+IWRAM+0x18000,len(candidate)-1):
            altered=bytearray(candidate);altered[at]^=1
            self.assertFalse(guard(raw['hns-frozen'],bytes(altered),len(candidate)),hex(at))
        with self.assertRaises(ValueError):new.publish_hns_spiritle(raw,oam,bytes(len(candidate)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.publish_hns_spiritle(raw,oam,candidate)
        self.assertEqual(new.recover_joint()[2],msha)
        self.assertEqual(new.publish_hns_spiritle(raw,oam,candidate),ARRIVAL_OWNER)
        self.assertEqual(new.ordinary_hns_spiritle_save(snap('saved'),snap('stable')),ACTUAL_FINAL_OWNER)
        self.assertEqual(new.verify_hns_spiritle_cold((live/'cold/cold.bin').read_bytes())['snapshot'],ACTUAL_COLD)
        end,ef,_,eb=new.recover_joint()
        self.assertEqual((end.generation,end.active,end.entries,ef[RR],ef[GG],eb.shared,eb.buckets),(51,HNS,s.entries,mf[RR],mf[GG],BALL_REWARD,bag.buckets))
        self.assertEqual(digest(ef[HNS]),ACTUAL_FLASH)
        with self.assertRaises(ValueError):new.ordinary_hns_spiritle_save(snap('saved'),snap('stable'))
        self.assertEqual(prior.read_bytes(),original)
if __name__=='__main__':unittest.main()
