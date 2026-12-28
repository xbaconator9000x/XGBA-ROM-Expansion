"""Portal-mode ordinary Save through the same owner, original fixtures only."""
import os,struct,subprocess,tempfile,unittest
from pathlib import Path
from test_xgba_resident_pc_bag_owner import BagOwner, bag_flash, RR, GG, RAM, IWRAM, FLASH, SB, BASE
from xgba_resident_pc_frozen_plan import prepare_save,Event,SAVE_READY
from xgba_shared_pc_ledger import checksum,put16
from xgba_tardis_pair_bag_live import region
import xgba_tardis_rr_bag as rb
import xgba_tardis_ghost_bag as gb

def field_flash(world,raw,qty,gen,coords):
    f=bytearray(bag_flash(world,raw,qty,1,gen=gen))
    layout=rb.RR_LAYOUT if world==RR else gb.FR_LAYOUT
    _,sections=region(world).checked_sections(bytes(f),layout)
    at=sections[1];f[at:at+6]=struct.pack('<hhBB',*coords)
    put16(f,at+0xff6,checksum(f[at:at+layout[1][1]]))
    return bytes(f)

class FieldSave(unittest.TestCase):
    def setUp(self):
        self.f=BagOwner()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()

    def test_field_save_preserves_bag_pc_and_dormant_region(self):
        f=self.f
        new=field_flash(RR,f.flashes[RR],4,2,(19,27,3,12))
        raw=f.snapshot(RR,new)
        e=Event(SAVE_READY,6,1,7,0,0)
        with self.assertRaisesRegex(ValueError,'coordinates'):
            prepare_save(f.p,e,raw,f.h)
        plan=prepare_save(f.p,e,raw,f.h,portal_mode=True)
        receipt=f.p.view(RR).publish(plan.next_store,new,expected_sha=f.h,bag_snapshot=raw)
        s,flashes,h,bag=f.p.recover_joint()
        self.assertEqual((s.generation,h),(1,receipt))
        self.assertEqual(s.entries,f.s.entries)
        self.assertEqual(flashes[GG],f.flashes[GG])
        self.assertEqual(bag.shared,(('item:POKE_BALL','single-use',4),('tm:THUNDERBOLT','reusable',1)))
        self.assertEqual(bag.buckets,f.bag.buckets)
        with self.assertRaisesRegex(ValueError,'stale'):
            prepare_save(f.p,e,raw,f.h,portal_mode=True)

    def test_post_portal_native_scratch_allows_normal_save_but_not_selector(self):
        f=self.f;new=field_flash(RR,f.flashes[RR],4,2,(19,27,3,12))
        e=Event(SAVE_READY,6,1,7,0,0)
        for token,magic in ((20,14),(3,14),(0xb001,0xc105),(3,13),(25,14)):
            raw=bytearray(f.snapshot(RR,new));raw[0x370b8:0x370bc]=struct.pack('<HH',token,magic)
            if magic==14 and token in (20,3):self.assertEqual(prepare_save(f.p,e,bytes(raw),f.h,portal_mode=True).flash,new)
            else:
                with self.assertRaisesRegex(ValueError,'selector token'):prepare_save(f.p,e,bytes(raw),f.h,portal_mode=True)
    def test_field_save_refuses_mismatch_and_invalid_location(self):
        f=self.f;new=field_flash(RR,f.flashes[RR],4,2,(19,27,3,12))
        raw=f.snapshot(RR,new);e=Event(SAVE_READY,6,1,7,0,0)
        for i in (SB-BASE,SB-BASE+4,RAM+0x30f0,0x370b8,0x3c354+2):
            bad=bytearray(raw);bad[i]^=1
            with self.subTest(i=i),self.assertRaises(ValueError):
                prepare_save(f.p,e,bytes(bad),f.h,portal_mode=True)
        invalid=field_flash(RR,f.flashes[RR],4,2,(19,27,255,12))
        with self.assertRaisesRegex(ValueError,'position/map'):
            prepare_save(f.p,e,f.snapshot(RR,invalid),f.h,portal_mode=True)
        self.assertEqual(f.p.recover_joint(),(f.s,f.flashes,f.h,f.bag))

    def test_native_fixture_save_observer_both_profiles(self):
        native=os.environ.get('XGBA_FIELD_SAVE_NATIVE')
        if not native:self.skipTest('actual pinned native executable not configured')
        f=self.f
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for w,profile in ((RR,1),(GG,2)):
                a=f.snapshot(w,f.flashes[w])
                b=f.snapshot(w,field_flash(w,f.flashes[w],4,2,(19,27,3,12)))
                for name,raw in (('before',a),('after',b)):
                    (p/name).write_bytes(raw)
                subprocess.run([native,'--original-field-save',str(profile),str(p/'before'),str(p/'after')],check=True)

if __name__=='__main__':unittest.main()
