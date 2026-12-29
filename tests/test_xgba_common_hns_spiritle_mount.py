"""R144 exact native H&S diagnostic view, no primary travel publication."""
import os,json,unittest
from pathlib import Path
from unittest.mock import patch
from xgba_common_hns_spiritle_mount import *
from test_xgba_three_resident_prepared import PreparedThree

@unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_R144_LIVE','XGBA_R130_ROOT','XGBA_R128_PAIR','XGBA_R128_INPUTS','XGBA_R128_OWNER')),'private R144 exact native evidence required')
class CommonSpiritle(unittest.TestCase):
    def test_hns_mount_and_reviewed_native_receipts(self):
        base=Path(os.environ['XGBA_R130_ROOT']);live=Path(os.environ['XGBA_R144_LIVE'])
        f=PreparedThree();f.setUp();self.addCleanup(f.doCleanups)
        f.owner.migrate(f.legacy,f.legacy.recover_joint()[2],f.s,f.stable,f.raw,f.oam)
        t=capture(RR,f.owner.carts[RR].original,f.owner.recover_joint()[1][RR]).player
        retired=tuple(tuple(x) for x in dict(json.loads((base/'XGBA-R132-scoped-return-owner-private.json').read_bytes())['payload']['bag']['buckets'])[GG])
        prior=base/'XGBA-R143-primary-ghost-rival-owner-private.json';original=prior.read_bytes()
        path=f.path.with_name('hns-spiritle-owner.json');path.write_bytes(original);path.chmod(0o600)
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
        old=PrimaryGhostRivalOwner(*a,**origin);s,fl,sha,bag=old.recover_joint()
        self.assertEqual((sha,s.generation,s.active),(R143,47,GG))
        hm=base/'r144-spiritle-pack/manifest.json';hmounted,receipt=materialize_spiritle(g.original,h.selector,hm)
        self.assertEqual((digest(hmounted),receipt['manifest_sha'],receipt['slot']),(HNS_SPIRITLE_MOUNT,SPIRITLE_PACK,1525))
        self.assertEqual(receipt['framing']['back.tiles']['after'][-1],49)
        self.assertEqual(receipt['framing']['front.tiles']['after'][-1],50)
        slot=allocate_hns_species(h.selector,(CANON_SPIRITLE,))
        self.assertEqual(slot,(Slot(CANON_SPIRITLE,1525),))
        self.assertEqual(allocate_hns_species(h.selector,('origin.next',CANON_SPIRITLE),prior=slot),(*slot,Slot('origin.next',1526)))
        for ids,prior_slots in (((CANON_SPIRITLE,CANON_SPIRITLE),()),(('another',),slot),((CANON_SPIRITLE,),(Slot(CANON_SPIRITLE,7),)),(tuple(f'a.{i}' for i in range(49)),())):
            with self.assertRaises(ValueError):allocate_hns_species(h.selector,ids,prior=prior_slots)
        for i in (7,722,1524,1526,1573):
            self.assertEqual(hmounted[HNS_TABLE+i*268:HNS_TABLE+(i+1)*268],h.selector[HNS_TABLE+i*268:HNS_TABLE+(i+1)*268])
        with self.assertRaises(ValueError):allocate_hns_species(hmounted,(CANON_SPIRITLE,))
        with self.assertRaises(ValueError):hns_spiritle_candidate(sp,t)
        new=CommonHnsSpiritleOwner(*a,**origin,hns_mounted=hmounted,hns_manifest=hm)
        self.assertEqual(digest(new.hns_spiritle),HNS_SPIRITLE_CARD)
        self.assertEqual(u16(unpack_record(new.hns_spiritle)[2]['G'],0)&2047,1525)
        self.assertEqual(unpack_record(new.hns_spiritle)[2]['A'][:10],struct.pack('<4H2B',935,39,0,0,35,30))
        with self.assertRaises(ValueError):new.spiritile.revision(1).view(RR)
        v=tuple((live/n).read_bytes() for n in ('cold.bin','saved.bin','stable.bin'))
        for i in range(len(v)):
            wrong=list(v);wrong[i]=bytes(len(v[i]))
            with self.assertRaises(ValueError):new.register_hns_spiritle(old,*wrong)
        with patch('xgba_resident_pc_multi_owner.os.replace',side_effect=OSError('before replace')):
            with self.assertRaises(OSError):new.register_hns_spiritle(old,*v)
        self.assertEqual(path.read_bytes(),original)
        self.assertEqual(new.register_hns_spiritle(old,*v),'963dc9f50aa07a6c0a7bb32ae098e28385d70e818a3e6b88a4cdc284be4f7051')
        end,ef,_,eb=new.recover_joint()
        self.assertEqual((end.generation,end.active,end.entries,ef,eb.shared,eb.buckets),(48,GG,s.entries,fl,bag.shared,bag.buckets))
        self.assertEqual(prior.read_bytes(),original)
if __name__=='__main__':unittest.main()
