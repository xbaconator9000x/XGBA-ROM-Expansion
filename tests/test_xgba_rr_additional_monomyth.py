"""Native origin catalogue and three concurrent RR species bindings."""
import os,unittest
from pathlib import Path
from dataclasses import replace
from xgba_rr_additional_monomyth import *
from xgba_rr_resident_avatar import avatar
from xgba_tardis_party import u16,u32

class ReviewedRegistry(unittest.TestCase):
    def test_unreviewed_profile_rejected(self):
        with self.assertRaises(ValueError):
            materialize_additional(b'',Path('missing'),Path('missing'),replace(CAROOT,slot=253))

@unittest.skipUnless(os.getenv('XGBA_R88_MATCHUP_INPUTS') and os.getenv('XGBA_MONOMYTH_DONOR') and os.getenv('XGBA_SMOL_DECODER') and os.getenv('XGBA_HNS_DONOR'),'private exact inputs')
class ExactNative(unittest.TestCase):
    def test_shared_native_three_species(self):
        import tempfile
        d=Path(os.environ['XGBA_R88_MATCHUP_INPUTS']);rr=(d/'rr.gba').read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            m=build_catalog((d/'ghost.gba').read_bytes(),Path(os.environ['XGBA_MONOMYTH_DONOR']).read_bytes(),Path(tmp)/'catalog')
            decoder=Path(os.environ['XGBA_SMOL_DECODER']);parent=materialize(rr,m,decoder);out=materialize_caroot(rr,m,decoder)
            self.assertEqual(digest(out),'679891de87a2189a3f9bdab6b14ceeadf7dae38a96a83097779c06a0adc6ef0b')
            for a,n in ((RR_STATS,28),(RR_NAMES,11),(0x17fa1c4,8),(0x17b6dc4,8),(0x1811208,8),(0x181edc8,8),(0x180175c,4)):
                self.assertEqual(parent[a+252*n:a+254*n],out[a+252*n:a+254*n])
            self.assertEqual(u16(out,0x23b7f4),254)
            self.assertEqual(out[RR_STATS+28*254:RR_STATS+28*254+8],bytes(CAROOT.stat_type_bytes))
            self.assertEqual(out[RR_STATS+28*254+22:RR_STATS+28*254+27],bytes((140,12,0,128,146)))
            self.assertEqual(digest(avatar(Path(os.environ['XGBA_HNS_DONOR']).read_bytes(),out,'rr')),'004a5bd010562bfedf639c5e14d8a590da083a8d7dbec85459d035c0b29f776f')

    def test_actual_native_battle_receipt(self):
        d=Path(os.environ['XGBA_R88_MATCHUP_INPUTS'])
        first=(d/'ram-both.ewram').read_bytes();after=(d/'ram-turn.ewram').read_bytes()
        self.assertEqual(len(first),len(after));self.assertEqual(len(first),0x40000)
        for raw,pp,otherhp,growthpp in ((first,35,22,20),(after,34,17,19)):
            self.assertEqual(u16(raw,0x23be4),252);self.assertEqual(u16(raw,0x23c3c),254)
            self.assertEqual(raw[0x23be4+32:0x23be4+35],bytes((83,12,7)))
            self.assertEqual(raw[0x23c3c+32:0x23c3c+35],bytes((12,12,12)))
            self.assertEqual(u32(raw,0x24284),3807359465)
            self.assertEqual(raw[0x24284+52],pp)
            self.assertEqual(raw[0x2402c+53],growthpp)
            self.assertEqual(u16(raw,0x2402c+86),otherhp)
            self.assertEqual(u16(raw,0x24284+86),19)
        self.assertEqual((first[0x23c3c+25],first[0x23c3c+28]),(6,6))
        self.assertEqual((after[0x23c3c+25],after[0x23c3c+28]),(7,7))
        self.assertEqual((d/'fr-r88-gold.sav').read_bytes(),(d/'rr-caroot.sav').read_bytes())
