import struct,sys,unittest,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_ups import decode
from xgba_tardis_hns_source import PIXELS,PIXEL_INDEX,ROUTE_IDS,LABELS,event_script,HANDSHAKE_C

def patch(source,target):
    # small fixture: change byte 1, append two bytes.
    body=b'UPS1'+bytes([len(source)|128,len(target)|128,129,source[1]^target[1],0,128,target[3],target[4],0])+struct.pack('<II',zlib.crc32(source),zlib.crc32(target))
    return body+struct.pack('<I',zlib.crc32(body))
class Tests(unittest.TestCase):
    def test_extend(self):
        a=b'abc';b=b'aZcde';self.assertEqual(decode(a,patch(a,b)),b)
    def test_wrong_or_corrupt_input(self):
        a=b'abc';b=b'aZcde';p=patch(a,b)
        for base,ups in ((b'xxx',p),(a,p[:-1]+b'0'),(a,b'UPS1')):
            with self.assertRaises(ValueError):decode(base,ups)
    def test_sprite_and_menu_consistency(self):
        self.assertEqual(len(PIXELS),32);self.assertTrue(all(len(row)==32 for row in PIXELS));self.assertLessEqual(len(PIXEL_INDEX),16)
        for n,label in zip(ROUTE_IDS,LABELS):
            self.assertIn(f'XgbaTardis_Choose{n}',event_script());self.assertIn(label,event_script())
        self.assertIn('TARDIS_REG(8) & (1u << target)',HANDSHAKE_C);self.assertIn('gSpecialVar_Result = 0',HANDSHAKE_C)
