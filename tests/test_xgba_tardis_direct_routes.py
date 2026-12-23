import os,struct,sys,unittest,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_direct_routes import choices,ready_mask
from xgba_tardis_direct_ee import menu,patch as ee_patch,build_request
from xgba_tardis_direct_fr import patch as fr_patch,FREE,TABLE,TABLE_REFS,TABLE_COUNT
from xgba_tardis_direct_source import script,native_request
class DirectRoutes(unittest.TestCase):
    def test_all_42_ordered_pairs(self):
        pairs={(current,i) for current in range(1,8) for i,_ in choices(current)}
        self.assertEqual(len(pairs),42);self.assertNotIn((2,2),pairs)
        self.assertIn((2,1),pairs);self.assertIn((1,2),pairs)
        self.assertEqual(ready_mask(2,[1,2,7]),(1<<1)|(1<<7))
        with self.assertRaises(ValueError):ready_mask(1,[8])
    def test_menu_current_excluded(self):
        for cur in (1,2):
            s=script(cur,'Town');self.assertNotIn(f'DirectChoose{cur}::',s)
            self.assertEqual(s.count('goto_if_eq VAR_RESULT,'),8)
            self.assertIn(f'target == {cur}',native_request(cur))
        raw,labels=menu(0x09ff0054,0x09ff0001,current=2,labels=True)
        self.assertNotIn('route2',labels);self.assertEqual(len([k for k in labels if k.startswith('route')]),6)
    def test_wrong_rom_refused(self):
        with self.assertRaises(ValueError):ee_patch(bytes(33554432),b'bad')
        with self.assertRaises(ValueError):fr_patch(bytes(16777216),b'bad')
    @unittest.skipUnless(all(os.getenv(k) for k in ['DIRECT_EE_ROM','DIRECT_FR_ROM','DIRECT_TOOLCHAIN']),'private exact inputs not supplied')
    def test_exact_native_patches(self):
        ee=Path(os.environ['DIRECT_EE_ROM']).read_bytes();fr=Path(os.environ['DIRECT_FR_ROM']).read_bytes();tools=os.environ['DIRECT_TOOLCHAIN']
        a=ee_patch(ee,build_request(tools));b=fr_patch(fr,build_request(tools,1))
        self.assertEqual(hashlib.sha256(a).hexdigest(),'fcf389e92a3b8aeccb097e8852159b74874b76d7343c7816f2d337029d8319cf')
        self.assertEqual(hashlib.sha256(b).hexdigest(),'19456f3b73fe97b92a5d0043c13436d1f77ed7c5a6c38ad8fffb2c02ed62e0dc')
        for off in TABLE_REFS:
            table_ptr=struct.unpack_from('<I',b,off)[0]-0x8000000
            self.assertEqual(b[table_ptr:table_ptr+TABLE_COUNT*8],fr[TABLE:TABLE+TABLE_COUNT*8])
            self.assertEqual(b[table_ptr+TABLE_COUNT*8+4],7)
if __name__=='__main__':unittest.main()
