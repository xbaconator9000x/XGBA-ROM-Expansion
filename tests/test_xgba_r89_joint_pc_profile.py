"""R89 scoped profile and narrow mutable-record custody; private data external."""
import os,sys,unittest,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_joint_resident import registry,initialize as initialize_joint
from xgba_shared_pc_ledger import *
from xgba_shared_pc_rr_ghost import RR,GG,with_friendship_ghost,with_friendship_rr
from xgba_tardis_party import unpack_record
from xgba_tardis_pair_bag_live import RR_ROWLET_ONLY_ROM
from xgba_shared_pc_bag import GUARDED
ROOT=Path(os.getenv('XGBA_R89_INPUT','/not-provided'))
class R89(unittest.TestCase):
    def test_scoped_pin_distinct(self):
        self.assertNotEqual(RR_ROWLET_ONLY_ROM,GUARDED[RR])
        self.assertEqual(len(RR_ROWLET_ONLY_ROM),64)
    @unittest.skipUnless(ROOT.exists(),'private owner-provided exact receipts required')
    def test_friendship_only_binding(self):
        p=ROOT;f=p/'receipts';ps,bs,roms=registry(f,p/'ghost.exact.gba',p/'rr.exact.gba')
        q,r=bs
        self.assertEqual(q.revision(0).canonical[41],59)
        self.assertEqual(q.revision(1).canonical[41],61)
        # Existing +2 revision is unchanged; newly reviewed higher native
        # friendship changes preserve PID/OT, all remaining bytes and exact
        # origin encrypted substructures in both party and storage variants.
        for b in bs:
            original=b.revision(0)
            for revision in b.revisions:
                rg=revision.view(GG).parties[0];rr=revision.view(RR).parties[0];n=rr[41]
                self.assertEqual(with_friendship_rr(original.view(RR).parties[0],n),rr)
                self.assertEqual(with_friendship_ghost(original.view(GG).parties[0],n),rg)
                if revision.view(GG).boxed:
                    self.assertEqual(revision.view(GG).boxed,rg[:80])
                    raw=original.view(RR).boxed
                    self.assertEqual(revision.view(RR).boxed,raw[:37]+bytes([n])+raw[38:])
        middle=next(x.number for x in q.revisions if x.canonical[41]==60)
        self.assertGreater(middle,1) # old +2 ID stays 1
        self.assertEqual((q.rank(0),q.rank(middle),q.rank(1)),(59,60,61))
        g=(f/'XGBA-R76-native-boxed-private/ghost-boxed-normal.sav').read_bytes()
        rr=(f/'XGBA-R73-evolved-return-private/native/rr-normal-evolved.sav').read_bytes()
        state,bs=initialize_joint(f,p/'ghost.exact.gba',p/'rr.exact.gba',g,rr,1)
        before=read(ps[GG],roms[GG],g)
        # Isolated synthetic delta on the genuine prior checkpoint, not a
        # new native catch: retired revision and illicit held item must fail.
        desired=(Owned(q.identity,2,Position('party',0)),Owned(r.identity,1,Position('box',1)))
        newer=rewrite(before,desired,bs);a=read(ps[GG],roms[GG],newer)
        self.assertEqual(observe(a,bs),desired)
        mid=(Owned(q.identity,middle,Position('party',0)),Owned(r.identity,0,Position('box',1)))
        mn=read(ps[GG],roms[GG],rewrite(before,mid,bs))
        self.assertEqual(observe(mn,bs,state.pc.owned),mid)
        later=(Owned(q.identity,1,Position('party',0)),Owned(r.identity,0,Position('box',1)))
        ln=read(ps[GG],roms[GG],rewrite(before,later,bs))
        self.assertEqual(observe(ln,bs,mid),later)
        with self.assertRaises(ValueError):observe(mn,bs,later)
        with self.assertRaises(ValueError):observe(before,bs,desired)
        raw=bytearray(a.party[0]);raw[35]^=1
        from dataclasses import replace
        with self.assertRaises(ValueError):observe(replace(a,party=(bytes(raw),)),bs,desired)
if __name__=='__main__':unittest.main()
