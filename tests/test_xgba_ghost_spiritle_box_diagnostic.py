"""R154 isolated exact current Ghost boxed projection and native observation."""
import os,json,gzip,unittest
from pathlib import Path
from xgba_ghost_spiritle_box_diagnostic import *
from test_xgba_three_resident_prepared import PreparedThree
@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R153_LIVE','XGBA_R152_LIVE','XGBA_R151_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'exact private native receipts required')
class GhostSpiritleBoxDiagnostic(unittest.TestCase):
    def test_isolated_candidate(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R151_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=Path(os.environ['XGBA_R153_LIVE'])/'owner.json.gz';original=gzip.decompress(prior.read_bytes())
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
        new=PrimaryBoxedDepartureOwner(*a,**opts,party_after=initial.party,name_party=final.party,rr_manifest=hm,rr_party_after=old_native.party,rr_portal_party=current.party,deposit_party=deposit.party,spiritle_box=deposit.boxed[0][1])

        rom,seed,canonical=prepare_diagnostic(new)
        self.assertEqual(digest(rom),'0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677')
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(gzip.decompress(prior.read_bytes()),original)
        print('diagnostic seed',digest(seed),'canonical',digest(canonical),'box',digest(canonical[:80]))
        if os.getenv('XGBA_R154_OUT'):
            out=Path(os.environ['XGBA_R154_OUT']);out.mkdir(exist_ok=True)
            (out/'isolated-seed.sav.gz').write_bytes(gzip.compress(seed,mtime=0))
        if os.getenv('XGBA_R154_PROOF'):
            out=Path(os.environ['XGBA_R154_PROOF'])
            snaps=tuple(gzip.decompress((out/(n+'.bin.gz')).read_bytes()) for n in ('initial','withdrawal-live','saved','stable','field','cold'))
            binding,healed=verify_diagnostic(new,*snaps)
            self.assertEqual(digest(healed),HEALED)
            self.assertEqual(binding.revision(4).canonical,canonical)
            self.assertEqual(binding.revision(4).view(GG).boxed,canonical[:80])
            self.assertEqual(u16(canonical,86),14);self.assertEqual(u16(healed,86),19)
            with self.assertRaises(ValueError):observed_ghost_withdrawal_hp(canonical,canonical)
            with self.assertRaises(ValueError):observed_ghost_withdrawal_hp(canonical,healed[:8]+bytes([healed[8]^1])+healed[9:])
            with self.assertRaises(ValueError):verify_diagnostic(new,*snaps[:-1],bytes(len(snaps[-1])))
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(gzip.decompress(prior.read_bytes()),original)
            with self.assertRaises(ValueError):require_reviewed_box_target(new,GG)
if __name__=='__main__':unittest.main()
