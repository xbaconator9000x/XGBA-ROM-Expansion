import struct
import unittest
from unittest.mock import patch

import xgba_cfru_compressed_box as box
from xgba_shared_pc_ledger import View


class CompressedBoxTests(unittest.TestCase):
    def setUp(self):
        self.rom = bytearray(4096)
        self.p = box.NativeProfile(box.RR, (), (), 100, 300, 13, 5,
                                   600, 900, 10, 1200, 3, True)
        self.auth = patch.object(box, 'authenticate', return_value=self.p)
        self.auth.start()
        self.addCleanup(self.auth.stop)
        self.rom[100+4] = 35
        for i, pp in enumerate((20, 25, 24, 7), 1):
            self.rom[100+i*12+4] = pp
            self.rom[300+i*13:302+i*13] = b'\xbb\xff'
        self.rom[600+56:600+62] = bytes(range(20, 26))
        self.rom[900+22:902+22] = b'\xbb\xff'
        self.rom[1244:1246] = b'\xbb\xff'
        self.rom[1244+26] = 1
        a = bytearray(100)
        a[:8] = b'\x01\x02\x03\x04\x05\x06\x07\x08'
        a[18:20] = b'\x02\x02'
        a[32:43] = struct.pack('<HHIBBB', 2, 1, 125, 0x39, 77, 3)
        a[44:52] = struct.pack('<4H', 1, 2, 3, 4)
        a[52:56] = bytes((3, 4, 5, 1))
        a[56:62] = bytes((8, 0, 1, 252, 180, 1))
        a[68:76] = struct.pack('<BBHI', 0, 5, 0x185, 0x80000023)
        a[79] = 0x80
        a[84:100] = struct.pack('<BB7H', 5, 255, 7, 22, 12, 13, 14, 15, 16)
        self.card = bytes(a)
        self.view = View(box.RR, (self.card,), None)

    def test_native_fields_and_pp(self):
        raw = box.encode_box(box.RR, self.rom, self.card, self.view)
        self.assertEqual(len(raw), 58)
        self.assertEqual(raw[:39], self.card[:28] + self.card[32:43])
        self.assertEqual(raw[39:44], bytes.fromhex('0108300001'))
        d = box.decode_box(box.RR, self.rom, raw)
        self.assertEqual((d.species_id, d.held_item_id, d.moves), (2, 1, (1, 2, 3, 4)))
        self.assertEqual(d.evs, (8, 0, 1, 252, 180, 1))
        self.assertEqual(d.ivs, (3, 1, 0, 0, 0, 0))
        self.assertEqual(d.hidden_ability_bit, 1)
        self.assertEqual(d.native_restored_pp, (24, 35, 38, 7))
        native = bytearray(d.native_box80 + self.card[80:])
        native[86:88] = native[88:90]
        self.assertEqual(bytes(native), box.verify_withdrawal(box.RR, self.rom, self.card, raw, native, self.view))
        native[52] -= 1
        with self.assertRaises(ValueError):
            box.verify_withdrawal(box.RR, self.rom, self.card, raw, native, self.view)

    def test_refuse_unreviewed_and_lossy(self):
        for offset, value in ((19, 6), (28, 1), (43, 1), (62, 1),
                              (76, 1), (85, 0), (52, 255), (56, 253),
                              (75, 192), (35, 255), (45, 4)):
            bad = bytearray(self.card)
            bad[offset] = value
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                box.encode_box(box.RR, self.rom, bad, View(box.RR, (bytes(bad),), None))
        raw = box.encode_box(box.RR, self.rom, self.card, self.view)
        wrong = bytearray(raw)
        wrong[37] += 1
        with self.assertRaises(ValueError):
            box.verify_deposit(box.RR, self.rom, self.card, wrong, self.view)
        with self.assertRaises(ValueError):
            box.encode_box(box.RR, self.rom, self.card, View(box.RR, (self.card,), bytes(wrong)))
        with self.assertRaises(ValueError):
            box.encode_box(box.RR, self.rom, self.card, View(box.UB, (self.card,), None))

    def test_authentication_pin_fails_closed(self):
        self.auth.stop()
        with self.assertRaises(ValueError):
            box.authenticate(box.RR, bytes(32 << 20))
        with self.assertRaises(ValueError):
            box.authenticate('another-world', b'')


if __name__ == '__main__':
    unittest.main()
