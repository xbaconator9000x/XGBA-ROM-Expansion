"""Optional owner-native exact input acceptance; no cartridge distributed."""
import unittest,os,struct
from pathlib import Path
from xgba_ghost_no_ev_gain import preserve_earned_evs,PROFILE_PINS,ENTRY
from xgba_tardis_party import unpack_record
from xgba_tardis_opening_three import snapshot,FR_LAYOUT
from xgba_foreign_ghost_rowlet_pages import digest

class GhostNoEVTest(unittest.TestCase):
    def test_unreviewed_rejected(self):
        with self.assertRaises(ValueError): preserve_earned_evs(bytes(32<<20))

    @unittest.skipUnless(os.getenv('XGBA_R88_GHOST_FRAMED'), 'owner exact fixture missing')
    def test_patch_only_two_bytes(self):
        raw=Path(os.environ['XGBA_R88_GHOST_FRAMED']).read_bytes()
        out=preserve_earned_evs(raw)
        self.assertEqual(digest(out),PROFILE_PINS[digest(raw)])
        self.assertEqual(raw[:ENTRY],out[:ENTRY])
        self.assertEqual(raw[ENTRY+2:],out[ENTRY+2:])
        self.assertEqual(out[ENTRY:ENTRY+2],b'\x70\x47')

    @unittest.skipUnless(os.getenv('XGBA_R88_EV_RECEIPTS'),'private native receipts missing')
    def test_native_battle_flash(self):
        from zipfile import ZipFile
        with ZipFile(os.environ['XGBA_R88_EV_RECEIPTS']) as z:
            initial=z.read('seed.sav');post=z.read('final/after.sav')
        g,_,who,p=snapshot(initial,FR_LAYOUT,0x38)
        ng,_,owner,q=snapshot(post,FR_LAYOUT,0x38)
        self.assertEqual((g,ng),(2,3));self.assertEqual(who,owner)
        a,b=unpack_record(p[0]),unpack_record(q[0])
        self.assertEqual(a[:2],b[:2])
        self.assertEqual(a[2]['M'],b[2]['M'])
        self.assertEqual(a[2]['E'],b[2]['E'])
        self.assertEqual(b[2]['E'][:6],bytes([252,0,0,0,252,0]))
        self.assertEqual(struct.unpack_from('<I',a[2]['G'],4)[0],318)
        self.assertEqual(struct.unpack_from('<I',b[2]['G'],4)[0],343)
        self.assertEqual((a[2]['A'][10],b[2]['A'][10]),(30,29))
        self.assertEqual(struct.unpack_from('<6H',q[0],88),(30,14,17,12,20,17))
        self.assertEqual(p[1],q[1])
