"""Deterministic synthetic policy checks; real R84 fixture is separate."""
import struct
import unittest
from xgba_tardis_party import pack_record, unpack_record, put16, u16
from xgba_ghost_ev_escrow import reconcile,stats

def card(evs,*,hurt=0):
    # Fictional Hardy level 8 Squirtle card, custom EV/IV values.
    header=bytearray(struct.pack('<II',25,123)+bytes(24));header[19]=2
    p={key:bytearray(12) for key in 'GAEM'}
    put16(p['G'],0,7);p['E'][:6]=bytes(evs)
    struct.pack_into('<I',p['M'],4,sum(v<<(i*5) for i,v in enumerate((5,27,30,11,31,24))))
    tail=bytearray(20);tail[4]=8;tail[5]=255
    raw=pack_record(header,p,tail);values=stats(raw,bytes(evs))
    put16(tail,6,values[0]-hurt);struct.pack_into('<6H',tail,8,*values)
    return pack_record(header,p,tail)

class DisabledGhostEVTest(unittest.TestCase):
    def test_unchanged_native_ev(self):
        raw=card([0,252,0,0,0,0]);actual,receipt=reconcile(raw,raw)
        self.assertEqual(actual,raw)
        self.assertEqual(receipt['canonical'],[0,252,0,0,0,0])
    def test_zero_native_ev_restored_with_stats_and_damage(self):
        prior=card([252,252,0,0,0,0])
        ghost=card([0]*6,hurt=4)
        actual,receipt=reconcile(prior,ghost)
        self.assertEqual(unpack_record(actual)[2]['E'][:6],bytes([252,252,0,0,0,0]))
        self.assertEqual(struct.unpack_from('<6H',actual,88),stats(prior,bytes([252,252,0,0,0,0])))
        self.assertEqual(u16(actual,88)-u16(actual,86),4)
        self.assertEqual(receipt['observed'],[0]*6)
    def test_unreviewed_native_nonzero_ev_change_refused(self):
        with self.assertRaises(ValueError):
            reconcile(card([0,252,0,0,0,0]),card([0,251,0,0,0,0]))
    def test_inconsistent_native_zero_ev_stats_refused(self):
        raw=card([0]*6);p=unpack_record(raw)[2];tail=bytearray(raw[80:]);put16(tail,10,999)
        with self.assertRaises(ValueError):
            reconcile(card([0,252,0,0,0,0]),pack_record(raw[:32],p,tail))
