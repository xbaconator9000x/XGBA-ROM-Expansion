import os
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_pc_ee import *
from xgba_shared_pc_live import Aliases
from xgba_shared_pc_ee_replay import rr_canonical

class EmeraldPC(unittest.TestCase):
    def test_geometry(self):
        p=profile()
        self.assertEqual((p.count_offset,p.party_offset,p.count_width),(0x234,0x238,1))
        self.assertEqual((p.slots,p.width,p.storage_size),(420,80,34144))
        self.assertEqual(aliases(0x02001000,0x02009000),
            Aliases(0x02001000,0x02009000,0x02035be0,0x02035bf0,0x234,0x238,34144))
        with self.assertRaisesRegex(ValueError,'exact reviewed EE executable'):
            read(p,bytes(32<<20),bytes(0x20000))

    @unittest.skipUnless(all(os.environ.get(k) for k in ('XGBA_R80_ROM','XGBA_R80_RECEIPTS','XGBA_R80_RR_SAVE')),
                         'requires private R80 native receipts')
    def test_native_deposit_withdraw(self):
        r=Path(os.environ['XGBA_R80_RECEIPTS'])
        rom=Path(os.environ['XGBA_R80_ROM']).read_bytes()
        rr=rr_canonical(Path(os.environ['XGBA_R80_RR_SAVE']).read_bytes())
        a,b,c=((r/n).read_bytes() for n in ('diagnostic.sav','deposit/local.sav','withdraw/local.sav'))
        self.assertEqual(c,(r/'cold/local.sav').read_bytes())
        self.assertEqual(verify_cycle(rom,a,b,c,rr)['generations'],(2,3,4))
        with self.assertRaisesRegex(ValueError,'sequence'):
            verify_cycle(rom,a,a,c,rr)
        broken=bytearray(rom);broken[FLASH_TABLE]^=1
        with self.assertRaisesRegex(ValueError,'exact reviewed EE executable'):
            read(profile(),broken,a)
