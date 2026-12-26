import os,tempfile,unittest
from pathlib import Path
from xgba_hns_foreign_rowlet import *

class ForeignRowlet(unittest.TestCase):
    def setUp(self):
        keys=('HNS','GHOST','GG_SAVE','HNS_ROUTE','NATIVE_SAVE','COLD','BEFORE','TURN','GROWL')
        names=[os.environ.get('XGBA_R78_'+k) for k in keys]
        if not all(names):self.skipTest('exact private H&S/Ghost donors and native battle receipts required')
        self.h,self.g,self.gs,self.hs,*self.receipts=[Path(n).read_bytes() for n in names]
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cat=Path(self.tmp.name)/'origin'
        build(pages(self.g),self.cat)
        self.manifest=self.cat/'manifest.json'
        self.rom=bind(self.h,self.g,self.manifest);self.staged=stage(self.gs,self.hs,self.rom)

    def test_native_binding_and_original_rows_preserved(self):
        self.assertEqual(digest(self.rom),CANDIDATE)
        self.assertEqual(self.rom[SPECIES+722*268:SPECIES+723*268],self.h[SPECIES+722*268:SPECIES+723*268])
        self.assertEqual(self.h[SPECIES+SLOT*268:SPECIES+(SLOT+1)*268],bytes(268))
        native=self.rom[SPECIES+SLOT*268:SPECIES+(SLOT+1)*268]
        self.assertEqual(native[:8],bytes((45,49,49,45,65,65,13,8)))
        self.assertEqual(struct.unpack_from('<3H',native,24),(65,113,0))
        old=self.h[MOVES:MOVES+MOVE_ID*68]
        self.assertEqual(self.rom[MOVES:MOVES+MOVE_ID*68],old)
        new=u32(self.rom,0x1cc)-BASE
        self.assertEqual(self.rom[new:new+MOVE_ID*68],old)
        m=self.rom[new+MOVE_ID*68:new+(MOVE_ID+1)*68]
        self.assertEqual((u16(m,8),u16(m,10),u16(m,12)&127,m[14]),(1,0x1408,95,35))
        self.assertEqual(u32(self.rom,0x1c0810),935)
        self.assertEqual(digest(self.staged),'488caf297fd8a819e3fc9bfd0fe37c49c7b9e87aa9db156bf35da05642459565')

    def test_real_native_battle_and_ordinary_save_cold(self):
        receipt=verify_save(self.staged,*self.receipts)
        self.assertEqual(receipt['startle_pp'],(35,34))
        self.assertEqual(receipt['growl_opponent_attack_stage'],(6,5))
        self.assertEqual(receipt['native_save_generation'],6)

    def test_fail_closed_donors_and_receipts(self):
        for h,g in ((self.h[:-1],self.g),(self.h,self.g[:-1])):
            with self.assertRaises(ValueError):bind(h,g,self.manifest)
        with self.assertRaises(ValueError):stage(self.gs,self.hs,self.h)
        for i,offset in enumerate((0,0,PARTY_RAM+10,BATTLE+37,OPPONENT+42,OPPONENT+25)):
            a=[self.staged,*self.receipts]
            q=bytearray(a[i]);q[offset]^=1;a[i]=bytes(q)
            with self.subTest(i=i),self.assertRaises(ValueError):verify_save(*a)

if __name__=='__main__':unittest.main()
