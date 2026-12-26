"""Guarded exact private source tests; no donor data or save embedded."""
import os,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_rr_resident_showcase import *
from xgba_rr_resident_avatar import avatar

p=os.environ.get('XGBA_RR_RESIDENT_PRIVATE')
class Resident(unittest.TestCase):
    def test_wrong_inputs_rejected(self):
        with self.assertRaises(ValueError):ghost_at_box(bytes(131072),bytes(131072))
        with self.assertRaises(ValueError):target_add(bytes(131072),bytes(131072))
        with self.assertRaises(ValueError):avatar(b'',b'','rr')
    @unittest.skipUnless(p,'exact private native inputs required')
    def test_seed_stage_and_local_custody(self):
        q=Path(p);pallet=(q/'ghost-pallet-seed.sav').read_bytes();source=(q/'ghost-rowlet.sav').read_bytes();rr=(q/'rr-native-seed.sav').read_bytes()
        staged=ghost_at_box(pallet,source);after=target_add(source,rr)
        _,s=checked_sections(source,FR_LAYOUT);_,g=checked_sections(staged,FR_LAYOUT);_,r=checked_sections(rr,RR_LAYOUT);_,t=checked_sections(after,RR_LAYOUT)
        origin=source[s[1]+0x38:s[1]+0x9c]
        self.assertEqual(staged[g[1]:g[1]+6],bytes.fromhex('19000e000300'))
        self.assertEqual(staged[g[1]+0x38:g[1]+0x9c],origin)
        self.assertEqual(after[t[1]+0x38:t[1]+0x40],origin[:8])
        self.assertEqual(u32(after,t[1]+0x34),2)
        self.assertEqual(after[t[1]+0x9c:t[1]+0x100],rr[r[1]+0x38:r[1]+0x9c])
        self.assertEqual(after[t[1]:t[1]+0x34],rr[r[1]:r[1]+0x34])
        self.assertEqual(digest(source),GHOST_SAVE);self.assertEqual(digest(rr),RR_SEED)
    @unittest.skipUnless(p,'exact private native inputs required')
    def test_actual_avatar_bindings(self):
        q=Path(p);h=next(q.glob('Pokémon Heart*')).read_bytes();gg=(q/'ghost-donor.gba').read_bytes();rr=(q/'radical-red.gba').read_bytes()
        a=avatar(h,ghost_direct(gg,q/'orange.png'),'ghost');b=avatar(h,rr,'rr')
        self.assertEqual(a[0x35bb68:0x35bb68+9*256],h[0x51f954:0x51f954+9*256])
        self.assertEqual(b[0xeb8810:0xeb8810+9*256],h[0x51f954:0x51f954+9*256])
        self.assertEqual(b[0x11c2f4c:0x11c374c],h[0x71a068+3*2048:0x71a068+4*2048])
        self.assertEqual(b[0xe69ebc:0xe69ebc+10240],rr[0xe69ebc:0xe69ebc+10240])
        self.assertEqual(lz_page(b,u32(b,0x1149b80),32),h[0x713fc8:0x713fe8])
        self.assertEqual(digest(gg),SOURCE);self.assertEqual(digest(rr),RR_SHA)
    @unittest.skipUnless(p and os.environ.get('XGBA_RR_RESIDENT_RECEIPTS'),'private native captured evidence required')
    def test_actual_native_battle_and_gold_vram(self):
        q=Path(os.environ['XGBA_RR_RESIDENT_RECEIPTS']);d=(q/'battle.bin').read_bytes();v=(q/'video.bin').read_bytes();h=next(Path(p).glob('Pokémon Heart*')).read_bytes()
        self.assertEqual(d[0x23be4+32],83);self.assertEqual(d[0x23c3c+32],11)
        self.assertEqual(struct.unpack_from('<II',d,0x24284),(3807359465,2810879254))
        self.assertEqual(u16(d,0x242e8+32),155)
        self.assertEqual(struct.unpack_from('<HH',d,0x24284+86),(17,19))
        self.assertEqual(struct.unpack_from('<HH',d,0x2402c+86),(12,17))
        self.assertEqual(v[0x122a0:0x12aa0],h[0x71a068+3*2048:0x71a068+4*2048])
        self.assertEqual(v[0x18600:0x18620],h[0x713fc8:0x713fe8])
        log=(q/'trial.log').read_text();self.assertIn('PASS AUTHENTICATED LIVE FOREIGN ROWLET TRANSFER',log);self.assertIn('PASS SAME-PROCESS SOURCE SUSPENDED EXACT',log)
if __name__=='__main__':unittest.main()
