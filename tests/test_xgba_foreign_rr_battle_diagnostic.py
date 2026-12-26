"""Exact private inputs only; no ROM or native save bundled."""
import os,struct,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_foreign_rr_battle_diagnostic import *
from xgba_shared_species_store import load as load_store

class Diagnostic(unittest.TestCase):
    def test_reject_wrong_donors(self):
        with self.assertRaisesRegex(ValueError,'Monomyth donor'):mono_pages(bytes(1<<25))
        with self.assertRaisesRegex(ValueError,'RR donor'):materialize(bytes(1<<25),Path('absent'),Path('absent'))
        with self.assertRaisesRegex(ValueError,'native saves'):project_flash(bytes(1<<17),bytes(1<<17))

    @unittest.skipUnless(os.environ.get('XGBA_RR_PRIVATE_INPUTS') and os.environ.get('XGBA_MONOMYTH_DONOR') and os.environ.get('XGBA_SMOL_DECODER'),'exact owner private inputs and Smol decoder required')
    def test_exact_shared_catalog_and_native_bindings(self):
        p=Path(os.environ['XGBA_RR_PRIVATE_INPUTS']);decoder=Path(os.environ['XGBA_SMOL_DECODER'])
        rr=(p/'radical-red.gba').read_bytes();gg=(p/'ghost-donor.gba').read_bytes()
        mono=Path(os.environ['XGBA_MONOMYTH_DONOR']).read_bytes()
        source=(p/'ghost-rowlet.sav').read_bytes();seed=(p/'rr-native-seed/repro.sav').read_bytes()
        with tempfile.TemporaryDirectory() as t:
            m=build_catalog(gg,mono,Path(t)/'shared')
            catalogue=load_store(m);self.assertIn(PREFIX+'profile.json',catalogue.resources);self.assertIn(MONO_PREFIX+'profile.json',catalogue.resources)
            before=(digest(m.read_bytes()),digest((m.parent/'resources.bin').read_bytes()))
            native=materialize(rr,m,decoder)
            self.assertEqual(materialize(rr,m,decoder),native)
            self.assertEqual(before,(digest(m.read_bytes()),digest((m.parent/'resources.bin').read_bytes())))
            self.assertEqual(native[RR_NAMES+252*11:RR_NAMES+252*11+7],enc('Rowlet'))
            self.assertEqual(native[RR_NAMES+253*11:RR_NAMES+253*11+10],enc('Pelagecko'))
            self.assertEqual(native[RR_STATS+252*28:RR_STATS+252*28+8],bytes((45,49,49,45,65,65,12,7)))
            self.assertEqual(native[RR_STATS+253*28:RR_STATS+253*28+8],bytes((65,74,78,38,40,55,5,12)))
            self.assertEqual(native[RR_STATS+252*28+22:RR_STATS+252*28+27],bytes((65,83,0,128,0)))
            self.assertEqual(native[RR_STATS+253*28+22:RR_STATS+253*28+27],bytes((44,11,0,128,69)))
            self.assertEqual(native[RR_STATS+939*28:RR_STATS+940*28],rr[RR_STATS+939*28:RR_STATS+940*28])
            self.assertEqual(native[RR_STATS+7*28:RR_STATS+8*28],rr[RR_STATS+7*28:RR_STATS+8*28])
            self.assertEqual(native[RR_MOVE+33*12:RR_MOVE+34*12],rr[RR_MOVE+33*12:RR_MOVE+34*12])
            self.assertEqual(native[RR_MOVE+821*12+1:RR_MOVE+821*12+5],bytes((40,7,95,35)))
            self.assertEqual(u16(native,0x23b7f4),253);self.assertEqual(native[0x23b7f8:0x23b808],rr[0x23b7f8:0x23b808])
            self.assertEqual(native[0x1169968:0x1169968+48],rr[0x1169968:0x1169968+48])
            flash=project_flash(source,seed);_,gs=checked_sections(source,FR_LAYOUT);_,rs=checked_sections(seed,RR_LAYOUT)
            src=source[gs[1]+0x38:gs[1]+0x9c];target=flash[rs[1]+0x38:rs[1]+0x9c]
            self.assertEqual(src[:8],target[:8]);self.assertEqual(u16(target,32),252)
            self.assertEqual(struct.unpack_from('<4H',target,44),(821,829,0,0))
            self.assertEqual(u32(target,72)&0x3fffffff,u32(unpack_record(src)[2]['M'],4)&0x3fffffff)
            self.assertEqual(u32(target,72)>>31,0);self.assertEqual(target[80:],src[80:])
            self.assertEqual(flash[rs[1]:rs[1]+0x38],seed[rs[1]:rs[1]+0x38])
            self.assertEqual(digest(source),GHOST_SAVE);self.assertEqual(digest(seed),RR_SEED)
            self.assertEqual(digest(rr),RR_SHA);self.assertEqual(digest(gg),SOURCE);self.assertEqual(digest(mono),MONO_SHA)
if __name__=='__main__':unittest.main()
