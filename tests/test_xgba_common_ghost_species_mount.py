"""R141 exact sidecar allocation, native candidate and actual trip receipts."""
import ctypes,json,os,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_common_ghost_species_mount import *
from test_xgba_three_resident_prepared import PreparedThree

class CommonAllocator(unittest.TestCase):
    def test_stable_append_duplicate_and_capacity(self):
        self.assertEqual(allocate_slots(('z.species','a.species')),(Slot('a.species',442),Slot('z.species',443)))
        original=allocate_slots(('z.species',))
        self.assertEqual(allocate_slots(('a.species','z.species'),prior=original),(*original,Slot('a.species',443)))
        for ids,prior in [(('a.species','a.species'),()),(('a.species',),(Slot('z.species',442),)),(('a.species',),(Slot('a.species',152),)),(tuple(f'a.{i}' for i in range(70)),())]:
            with self.assertRaises(ValueError):allocate_slots(ids,prior=prior)

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R141_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private R141 exact native evidence required')
class NativeCommonGhost(unittest.TestCase):
    def test_actual_native_common_species_and_cold(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R141_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'XGBA-R140-native-chikorita-growl-return-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('common-owner.json');path.write_bytes(original);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        h,g,r=(f.owner.carts[w] for w in (HNS,GG,RR));hp,rp=(f.owner.profiles[w].native for w in (HNS,RR))
        card=read(hp,h.original,(base/'r138-live/saved.private.sav').read_bytes()).party[1]
        damage=read(hp,h.original,(base/'r138-live/damaged.private.sav').read_bytes()).party[1]
        rr_changed=read(rp,r.original,(base/'r140-live/saved.private.sav').read_bytes()).party[1]
        manifest=base/'r141-common-species/manifest.json';decoder='/tmp/yellow-scene-native/tools/compresSmol/compresSmol'
        mounted,receipt=materialize(h.original,g.original,g.selector,manifest,decoder)
        self.assertEqual((digest(mounted),receipt['native_prior_rows'],receipt['slots']),(MOUNT_SHA,442,[dict(canonical=CANON,native=442)]))
        for key,(off,width,n,pad) in REGISTRY.items():
            loc=references(g.original,off)[0];old=u32(g.selector,loc)-BASE;new=u32(mounted,loc)-BASE
            self.assertEqual(mounted[new:new+width*FIRST],g.selector[old:old+width*FIRST],key)
            for i in (1,152,440,441):self.assertEqual(mounted[new+i*width:new+(i+1)*width],g.selector[old+i*width:old+(i+1)*width],(key,i))
        loc=references(g.original,0x251fee)[0]
        self.assertEqual(u16(mounted,u32(mounted,loc)-BASE+2*(FIRST-1)),0)
        with self.assertRaises(ValueError):MountBatch(g.original,mounted)
        with self.assertRaises(ValueError):ghost_candidate(card)
        old=GrowlReturnOwner(*args,card,damage,rr_changed);new=CommonGhostOwner(*args,card,damage,rr_changed,mounted,manifest)
        s,fl,sha,bag=old.recover_joint()
        self.assertEqual((sha,s.generation,s.active),(R140,42,HNS))
        review=base/'r141-review';v=tuple((review/n).read_bytes() for n in ('cold.bin','saved.bin','stable.bin'))
        with self.assertRaises(ValueError):new.register_overlay(old,v[0],v[1],bytes(len(v[2])))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_overlay(old,*v)
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(new.register_overlay(old,*v),'167289be29c7299bf1f201b82ee874c0e2a18931850e4d5a414caf670bf2e743')
        ms,mf,msha,mb=new.recover_joint()
        self.assertEqual((ms.generation,ms.entries,mb.shared,mb.buckets,mf),(43,s.entries,(),bag.buckets,fl))
        def snap(n):return (live/(n+'.bin')).read_bytes()
        raw={k:snap(k) for k in ('hns-request','rr-boarded','rr-frozen','gg-boarded','gg-frozen')}
        oam={'hns-request':tuple((live/('hns-boarded.'+ext)).read_bytes() for ext in ('oam','vram'))}
        wrong=dict(raw);wrong['gg-frozen']=wrong['rr-frozen']
        with self.assertRaises(ValueError):new.prepare_ghost_overlay(wrong,oam)
        candidate=new.prepare_ghost_overlay(raw,oam)[-1]
        self.assertEqual(candidate,snap('gg-staged'))
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        source=p/'guard.c';libpath=p/'guard.so'
        source.write_text('#include "xgba_pc_joint_guard.h"\n'
                          'bool check(const uint8_t*a,const uint8_t*b,size_t n){return xgba_pc_joint_guard_portal(2,a,b,n);}\n')
        subprocess.run(['cc','-shared','-fPIC','-O2','-I',str(Path(__file__).resolve().parents[1]/'integration/mgba'),str(source),'-o',str(libpath)],check=True)
        lib=ctypes.CDLL(str(libpath));guard=lib.check;guard.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];guard.restype=ctypes.c_bool
        self.assertTrue(guard(raw['gg-frozen'],candidate,len(candidate)))
        for at in (0x100,0x370b8,RAM+0x30f0,RAM+0x5010,RAM+IWRAM+0x18000,len(candidate)-1):
            altered=bytearray(candidate);altered[at]^=1
            self.assertFalse(guard(raw['gg-frozen'],bytes(altered),len(candidate)),hex(at))
        with self.assertRaises(ValueError):new.publish_ghost_overlay(raw,oam,bytes(len(candidate)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.publish_ghost_overlay(raw,oam,candidate)
        self.assertEqual(new.recover_joint()[2],msha)
        self.assertEqual(new.publish_ghost_overlay(raw,oam,candidate),'ef9d2e0ebb5af0f9aee4fa0ecce9528f486417932b3957433534ceadfa47649c')
        self.assertEqual(new.ordinary_ghost_overlay_save(snap('saved'),snap('stable')),'ce95f929025afd1190e33535ae1f07f20b748b0f321288ebaa30a220b0d438f9')
        self.assertEqual(new.verify_cold_ghost_overlay((live/'cold/cold.bin').read_bytes())['snapshot'],'a3ca7e44802d0498e8b0a29613b823a09037616d20dec838371e53b8545956aa')
        end,ef,_,eb=new.recover_joint()
        self.assertEqual((end.generation,end.active,end.entries,ef[RR],ef[HNS],eb.shared,eb.buckets),(45,GG,ms.entries,mf[RR],mf[HNS],(),bag.buckets))
        final=next(x for x in end.entries if x.identity==STARTER_UID)
        self.assertEqual((final.revision,digest(final.canonical)),(3,HNS_CHANGED_CARD))
        live_party=read(new.profiles[GG].native,g.original,ef[GG])
        self.assertEqual((len(live_party.party),digest(live_party.party[1])),(2,GG_CARD))
        for world in (HNS,RR,GG):verify_same(t,capture(world,new.carts[world].original,ef[world]))
        with self.assertRaises(ValueError):new.ordinary_ghost_overlay_save(snap('saved'),snap('stable'))
        self.assertEqual(prior.read_bytes(),original)
if __name__=='__main__':unittest.main()
