import sys,os,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_r98_native_starter import *

P=Path(os.getenv('XGBA_R92_INPUT','/not-provided'));Q=Path(os.getenv('XGBA_R98_INPUT','/not-provided'))
@unittest.skipUnless(P.is_dir() and Q.is_dir(),'private owner-authorized native receipt inputs')
class Native(unittest.TestCase):
    def inputs(self):
        return (Q,P/'ghost.exact.gba',P/'rr.exact.gba',(Q/'rr-held-resident.gba').read_bytes(),(Q/'r98-rr-revisit.sav').read_bytes(),(Q/'r98-prebattle-native.sav').read_bytes())
    def test_native_starter_and_rival_earned_progression(self):
        a=verify_starter(*self.inputs())
        self.assertTrue(a['native_starter_appended'])
        b=verify_battle(*self.inputs(),(Q/'r98-postbattle-native.sav').read_bytes(),(Q/'r98-postbattle-cold.sav').read_bytes())
        self.assertEqual(b['native_rowlet_xp_gain'],114)
        self.assertEqual(b['native_rowlet_defense_ev_gain'],1)
    def test_unknown_same_size_native_checkpoint_refuses(self):
        x=self.inputs();bad=bytearray(x[-1]);bad[0]^=1
        with self.assertRaisesRegex(ValueError,'unreviewed native'):verify_starter(*x[:-1],bytes(bad))
        a=(Q/'r98-postbattle-native.sav').read_bytes();bad=bytearray(a);bad[-1]^=1
        with self.assertRaisesRegex(ValueError,'Save/cold'):verify_battle(*x,a,bytes(bad))
    def test_exact_native_acquisition_return_and_reversible_xp(self):
        import json
        from xgba_r98_resident_acquisition import acquisition,decode_current,GG,RR
        from xgba_shared_pc_ledger import read,stage,observe
        from xgba_tardis_party import unpack_record,u16,u32
        from xgba_trainer_identity import capture
        g,r=P/'ghost.exact.gba',P/'rr.exact.gba'
        prior=(Q/'r98-prior-ledger.json').read_bytes();a=(Q/'r98-return-native.sav').read_bytes();b=(Q/'gg-final-normal.sav').read_bytes()
        j,ps,bs,roms,t,origins=acquisition(prior,Q,g,r,a,b)
        self.assertEqual(len(j.pc.owned),2)
        staged=stage(j.pc,read(ps[RR],roms[RR],a),read(ps[GG],roms[GG],b),bs,4,roms)
        self.assertEqual(staged.source_after,a)
        self.assertEqual(staged.destination_after,(Q/'r98-ghost-arrival.sav').read_bytes())
        final=(Q/'r98-ghost-normal.sav').read_bytes();self.assertEqual(final,(Q/'r98-ghost-cold.sav').read_bytes())
        self.assertEqual(digest(final),'0d6d96085613931ccd7066f8dadace5dd5a710cd76fd8766142137ebfbe373e1')
        s=capture(GG,roms[GG],final);self.assertEqual((s.player,len(s.party),len(s.boxes)),(t,2,0))
        rowlet,cyndaquil=(unpack_record(c)[2] for c in s.party)
        self.assertEqual((u16(rowlet['G'],2),u32(rowlet['G'],4),rowlet['E'][2]),(197,318,1))
        self.assertEqual((u16(cyndaquil['G'],0),u16(cyndaquil['G'],2),u32(cyndaquil['G'],4)),(440,52,135))
        doc=json.loads((Q/'r98-promoted-ledger.json').read_bytes());z,ps,bs,roms,t,origins=decode_current(doc,Q,g,r)
        self.assertEqual(observe(read(ps[GG],roms[GG],final),bs,z.pc.owned),z.pc.owned)
        later=stage(z.pc,read(ps[GG],roms[GG],final),read(ps[RR],roms[RR],a),bs,5,roms)
        self.assertEqual(later.destination_after,a)
        self.assertEqual([u32(c,36) for c in read(ps[RR],roms[RR],later.destination_after).party],[318,134])
        bad=bytearray(prior);bad[-1]^=1
        with self.assertRaisesRegex(ValueError,'unreviewed acquisition'):acquisition(bytes(bad),Q,g,r,a,b)
        wrong=dict(doc,held_origins=[])
        with self.assertRaisesRegex(ValueError,'promoted native'):decode_current(wrong,Q,g,r)
        for names,h in ((('r98-ghost-party.ppm','r98-ghost-cold-party.ppm'),'a76d969e591c419c04776a96d20d95ea149cfc9c46f78fb18498c387d6d8262c'),
                        (('r98-ghost-rowlet-held.ppm','r98-ghost-cold-rowlet.ppm'),'e4ad3c6499057b6fb17e75957a1c041df795e561ea19db4c6ebd9fa18676cc59')):
            for n in names:self.assertEqual(digest((Q/n).read_bytes()),h)

if __name__=='__main__':unittest.main()
