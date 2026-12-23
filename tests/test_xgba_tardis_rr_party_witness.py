from pathlib import Path
import os
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from xgba_tardis_rr_party_witness import COUNT, PARTY, RECORD, RR_LAYOUT, compare_native_take, inspect, read_flash
from xgba_tardis_shared_potion import SIG, checksum


def mock_flash():
    raw = bytearray(b'\xff' * 131072)
    base = 0xe000
    for sid, (_, size) in enumerate(RR_LAYOUT):
        off = base + sid * 0x1000
        raw[off:off + 0x1000] = bytes(0x1000)
        if sid == 0:
            struct.pack_into('<I', raw, off + 10, 772033)
        if sid == 1:
            m = bytearray(RECORD)
            struct.pack_into('<II', m, 0, 12345, 772033)
            m[8:18] = bytes([187] + [255] * 9)
            m[18:20] = bytes([2, 2])
            m[20:27] = bytes([188] + [255] * 6)
            struct.pack_into('<HHI', m, 0x20, 155, 139, 134)
            struct.pack_into('<4H4B', m, 0x2c, 33, 43, 0, 0, 35, 30, 0, 0)
            struct.pack_into('<HI', m, 0x46, 517, sum((n + 1) << (5 * n) for n in range(6)))
            m[0x2a], m[0x54] = 3, 5
            struct.pack_into('<7H', m, 0x56, 19, 20, 9, 10, 12, 11, 12)
            struct.pack_into('<I', raw, off + COUNT, 1)
            raw[off + PARTY:off + PARTY + RECORD] = m
        struct.pack_into('<HHII', raw, off + 0xff4, sid, checksum(raw[off:off + size]), SIG, 1)
    return raw


class RadicalRedWitness(unittest.TestCase):
    def test_supported_fields_read_without_mutation(self):
        s = mock_flash()
        snapshot = bytes(s)
        gen, m = read_flash(s)
        self.assertEqual((gen, m.pid, m.ot_id, m.nature_id), (1, 12345, 772033, 20))
        self.assertEqual((m.moves, m.iv_h_a_d_s_sa_sd, m.hp, m.max_hp),
                         ((33, 43, 0, 0), (1, 2, 3, 4, 5, 6), 19, 20))
        self.assertEqual(s, snapshot)

    def test_corrupt_bank_and_unreviewed_rom_rejected(self):
        s = mock_flash()
        s[0xf000 + 0xfef] = 1  # Outside retail payload, inside RR checksum.
        with self.assertRaisesRegex(ValueError, 'valid native save bank'):
            read_flash(s)
        with self.assertRaisesRegex(ValueError, 'reviewed Radical Red'):
            inspect(b'wrong', s)

    def test_newer_incomplete_bank_rejected(self):
        s = mock_flash()
        struct.pack_into('<HHII', s, 0xff4, 0, 0, SIG, 2)
        with self.assertRaisesRegex(ValueError, 'Newer corrupt or incomplete'):
            read_flash(s)

    def test_unsupported_party_count_and_ot_mismatch_rejected(self):
        s = mock_flash()
        s[0xf000 + COUNT] = 2
        struct.pack_into('<H', s, 0xff6 + 0xf000, checksum(s[0xf000:0xfff0]))
        with self.assertRaisesRegex(ValueError, 'one-member'):
            read_flash(s)
        s = mock_flash()
        s[0xe00a] ^= 1
        struct.pack_into('<H', s, 0xff6 + 0xe000, checksum(s[0xe000:0xe000 + 3876]))
        with self.assertRaisesRegex(ValueError, 'OT'):
            read_flash(s)

    @unittest.skipUnless(os.getenv('XGBA_RR_ROM') and os.getenv('XGBA_RR_STARTER_FLASH'),
                         'Local authorized ROM and fictional Flash required')
    def test_local_native_specimen(self):
        r = inspect(Path(os.environ['XGBA_RR_ROM']).read_bytes(),
                    Path(os.environ['XGBA_RR_STARTER_FLASH']).read_bytes())
        m = r['starter']
        self.assertEqual((m['species_id'], m['moves'], m['pp'], m['level']),
                         (155, (33, 43, 0, 0), (35, 30, 0, 0), 5))
        self.assertEqual(m['hp'], m['max_hp'])
        self.assertFalse(r['native_write'])


    @unittest.skipUnless(all(os.getenv(k) for k in ('XGBA_RR_ROM', 'XGBA_RR_STARTER_FLASH',
                                                    'XGBA_RR_TAKEN_FLASH')), 'Local native pair required')
    def test_native_take_and_second_generation(self):
        rom, a, b = [Path(os.environ[k]).read_bytes() for k in (
            'XGBA_RR_ROM', 'XGBA_RR_STARTER_FLASH', 'XGBA_RR_TAKEN_FLASH')]
        r = compare_native_take(rom, a, b)
        self.assertEqual(r['native_party_record_changed_offsets'], [0x22])
        self.assertEqual(r['starter']['native_held_item_id'], 0)
        self.assertTrue(r['native_party_record_header_0x1c_0x1f_unchanged'])
        with self.assertRaisesRegex(ValueError, 'subsequent'):
            compare_native_take(rom, b, a)


if __name__ == '__main__':
    unittest.main()
