"""R152 exact primary native PC deposit and withdrawal, two independent cold boots."""
import os,json,gzip,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_hns_spiritle_pc_cycle import *
from test_xgba_three_resident_prepared import PreparedThree
@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R152_LIVE','XGBA_R151_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'exact private native R152 receipts required')
class PrimaryHnsPcCycle(unittest.TestCase):
    def test_actual_native_pc_cycle(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R151_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=live/'owner.json';original=prior.read_bytes()
        path=f.path.with_name('primary-rr-hns-owner.json');path.write_bytes(original);path.chmod(0o600)
        args=(path,f.extended,tuple(f.owner.carts.values()),t,retired)
        h,g,r=(f.owner.carts[w] for w in (HNS,GG,RR));hp,rp=(f.owner.profiles[w].native for w in (HNS,RR))
        card=read(hp,h.original,(base/'r138-live/saved.private.sav').read_bytes()).party[1]
        damage=read(hp,h.original,(base/'r138-live/damaged.private.sav').read_bytes()).party[1]
        rr_changed=read(rp,r.original,(base/'r140-live/saved.private.sav').read_bytes()).party[1]
        manifest=base/'r141-common-species/manifest.json';mounted,_=materialize(h.original,g.original,g.selector,manifest,'/tmp/yellow-scene-native/tools/compresSmol/compresSmol')
        a=(*args,card,damage,rr_changed,mounted,manifest);p=f.owner.profiles[GG].native
        sp=read(p,g.original,(base/'r142-starter/saved.private.sav').read_bytes()).party[2]
        n=read(p,g.original,(base/'r143-battle/saved.private.sav').read_bytes())
        origin=dict(spiritile=sp,gg_chiko_after=n.party[1],spiritle_after=n.party[2])
        hm=base/'r144-spiritle-pack/manifest.json';hmounted,_=materialize_spiritle(g.original,h.selector,hm)
        opts=dict(**origin,hns_mounted=hmounted,hns_manifest=hm)

        initial=read(hp,h.original,(base/'r146-battle/saved.private.sav').read_bytes())

        final=read(hp,h.original,(base/'r147-name/saved.private.sav').read_bytes())



        old_native=read(rp,r.original,(base/'r150/saved.private.sav').read_bytes())
        current=read(rp,r.original,(live/'portal.private.sav').read_bytes())
        old=PrimarySpiritleHnsReturnAfterBattle(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm,rr_party_after=old_native.party,rr_portal_party=current.party)
        proof=Path(os.environ['XGBA_R152_LIVE']);deposit=read(hp,h.original,(proof/'deposit.private.sav').read_bytes())
        new=PrimaryHnsSpiritlePcOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm,rr_party_after=old_native.party,rr_portal_party=current.party,deposit_party=deposit.party,spiritle_box=deposit.boxed[0][1])

        s0,fl0,sha0,bag0=old.recover_joint()
        self.assertEqual((sha0,s0.active,s0.generation),(R151_FINAL_OWNER,HNS,61))
        before=(live/'live/cold/cold.bin').read_bytes()
        def snap(n):return gzip.decompress((proof/(n+'.bin.gz')).read_bytes())
        a1,a2,b1,b2=(snap(n) for n in ('deposit','deposit-cold','withdrawal','withdrawal-cold'))
        with self.assertRaises(ValueError):new.deposit(old,before,a1,bytes(len(a2)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.deposit(old,before,a1,a2)
        self.assertEqual(path.read_bytes(),original)
        da=new.deposit(old,before,a1,a2)
        sd,fd,hd,bd=new.recover_joint()
        self.assertEqual((da,sd.generation,hd),(DEPOSIT_OWNER,62,DEPOSIT_OWNER))
        self.assertEqual(next(e.position for e in sd.entries if e.identity==SPIRITILE_UID),Logical('box',0))
        self.assertEqual((fd[RR],fd[GG],bd.buckets,bd.shared),(fl0[RR],fl0[GG],bag0.buckets,bag0.shared))
        deposited=path.read_bytes()
        with self.assertRaises(ValueError):new.withdraw(b1,bytes(len(b2)))
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.withdraw(b1,b2)
        self.assertEqual(path.read_bytes(),deposited)
        wa=new.withdraw(b1,b2)
        sw,fw,hw,bw=new.recover_joint()
        self.assertEqual((wa,sw.generation,hw),(WITHDRAW_OWNER,63,WITHDRAW_OWNER))
        self.assertEqual((fw[RR],fw[GG],bw.buckets,bw.shared),(fl0[RR],fl0[GG],bag0.buckets,bag0.shared))
        self.assertEqual(tuple((e.identity,e.position) for e in sw.entries),tuple((e.identity,e.position) for e in s0.entries))
        a,b=(read(hp,h.original,v) for v in (fl0[HNS],fw[HNS]))
        self.assertEqual(a.party[1:],b.party[1:]);self.assertEqual(a.storage,b.storage)
        self.assertEqual(prior.read_bytes(),original)
        if os.getenv('XGBA_R152_WRITE_PRIVATE')=='1':
            for name,data in [('deposit-owner',deposited),('withdrawal-owner',path.read_bytes())]:
                file=proof/(name+'.json.gz')
                file.write_bytes(gzip.compress(data,mtime=0));print(name,digest(data),digest(file.read_bytes()))
if __name__=='__main__':unittest.main()
