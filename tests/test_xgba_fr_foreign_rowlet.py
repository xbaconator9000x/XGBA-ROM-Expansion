import os,tempfile,unittest
from pathlib import Path
from xgba_fr_foreign_rowlet import *

class ForeignRowletFR(unittest.TestCase):
    def setUp(self):
        keys=('STOCK','FR','GHOST','GG_SAVE','FR_SAVE','TC','RECEIPTS')
        v=[os.environ.get('XGBA_R79_'+k) for k in keys]
        if not all(v):self.skipTest('exact owner private FR/Ghost source and native proof required')
        self.s,self.f,self.g,self.gs,self.fs=[Path(p).read_bytes() for p in v[:5]]
        self.tc=Path(v[5]);self.receipts=Path(v[6])
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.cat=Path(self.tmp.name)/'origin';build(pages(self.g),self.cat)
        self.manifest=self.cat/'manifest.json'
        self.rom=bind(self.s,self.f,self.g,self.manifest,self.tc)
        self.staged=stage(self.gs,self.fs);self.route=route_fixture(self.staged)
    def read(self,k):return (self.receipts/k).read_bytes()
    def test_appended_native_binding_and_guarded_tables(self):
        self.assertEqual(digest(self.rom),CANDIDATE)
        self.assertEqual(len(self.rom),32<<20)
        for old,header,w,n in ((0x245ee0,0x144,11,412),(0x254784,0x1bc,28,412),(0x250c04,0x1cc,12,355),(0x247094,0x148,13,355),(0x24fc40,0x1c0,13,78),(0x24fb08,0x1c4,4,78)):
            native=self.f[old:old+w*n];base=u32(self.rom,header)-BASE
            self.assertEqual(self.rom[old:old+w*n],native)
            self.assertEqual(self.rom[base:base+w*n],native)
        a=u32(self.rom,0x1bc)-BASE+SLOT*28
        self.assertEqual(self.rom[a+22:a+24],bytes((65,ABILITY)))
        self.assertEqual(self.rom[0x24f050:0x24f1a0],self.f[0x24f050:0x24f1a0])
        self.assertEqual(self.rom[0xd75fe:0xd7600],bytes.fromhex('b230'))
    def test_native_scrappy_damage_and_paired_controls(self):
        for name,a,f in [('normal-final',True,False),('no-scrappy-final',False,False),('fighting-final',True,True),('fighting-negative',False,True)]:
            with self.subTest(name=name):
                o,q=control(self.rom,self.route,a,f)
                self.assertEqual(digest(o),CONTROL_ROM)
                p=verify_control(self.read(name+'/before.bin'),self.read(name+'/turn.bin'),a,f)
                self.assertEqual(p['hp_after'],13 if a and f else 11 if a else 15)
    def test_native_original_moves_save_and_cold(self):
        self.assertEqual(verify_save(self.route,self.read('normal-save/native.sav'),self.read('cold/party.bin'),self.read('normal-save/before.bin'),self.read('normal-save/turn.bin'))['native_save_generation'],3)
    def test_fail_closed_donors_and_native_receipts(self):
        for s,f,g in ((self.s[:-1],self.f,self.g),(self.s,self.f[:-1],self.g),(self.s,self.f,self.g[:-1])):
            with self.assertRaises(ValueError):bind(s,f,g,self.manifest,self.tc)
        with self.assertRaises(ValueError):stage(self.gs,self.fs[:-1])
        with self.assertRaises(ValueError):route_fixture(self.route)
        x=self.read('normal-final/before.bin');y=self.read('normal-final/turn.bin')
        with self.assertRaises(ValueError):verify_control(x,x,True,False)
        with self.assertRaises(ValueError):verify_control(x,y,False,False)
        with self.assertRaises(ValueError):control(self.rom,self.staged)

if __name__=='__main__':unittest.main()
