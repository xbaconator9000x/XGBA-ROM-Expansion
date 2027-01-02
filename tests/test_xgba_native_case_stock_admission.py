"""Pure decoded-pocket admission tests. No cartridges or native saves."""
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import xgba_general_fr_codec as fr
import xgba_general_ub_od_codec as od

def pockets(keys=(), machines=(), items=()):
    return (('items', items), ('keys', keys), ('machines', machines))


class CaseStockAdmission(unittest.TestCase):
    def test_fr_inconsistent_decoded_stock_refused(self):
        for key in ((), ((364,2),), ((364,1),(364,1))):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "TM Case"):
                fr.partition_bag(pockets(key, ((305,1),)))
        self.assertEqual(fr.partition_bag(pockets(((364,1),), ((305,2),))),
                         ((('tm:PROTECT','single-use',2),), (('keys',364,1),)))

    def test_fr_read_boundary_does_not_publish_inconsistent_stock(self):
        # Tiny synthetic pocket rows only, not a ROM or Flash fixture.
        fields = {'keys': (2,1), 'machines': (6,1)}
        snapshot = SimpleNamespace(sections={0:0}, generation=1)
        data = lambda case: struct.pack('<5H', 0, *((case,1) if case else (0,0)), 305,1)
        with patch.object(fr, 'read', return_value=snapshot), \
             patch.object(fr, 'digest', return_value=fr.FR_SHA), \
             patch.object(fr, 'FR_KEY_OFFSET', 0), \
             patch.object(fr, 'POCKETS', fields), \
             patch.object(fr, 'field_spans', side_effect=lambda s,f,m: ((0,f[0],4),)):
            with self.assertRaisesRegex(ValueError, "TM Case"):
                fr.read_fr(b'', data(0))
            result = fr.read_fr(b'', data(364))
        self.assertEqual(result.shared, (('tm:PROTECT','single-use',1),))
        self.assertEqual(result.local, (('keys',364,1),))

    def test_od_capture_and_direct_writer_reject_inconsistent_ownership(self):
        for key,stock in (((),((307,1),)), (((364,1),),((307,2),)),
                          ((),((328,1),)), (((364,1),),((328,2),))):
            with self.subTest(key=key,stock=stock):
                native = SimpleNamespace(pockets=pockets(key,stock))
                with patch.object(od,'read',return_value=native):
                    with self.assertRaisesRegex(ValueError, "TM Case|reusable"):
                        od.capture('odyssey', b'', b'')
                # Refusal occurs before geometry or candidate byte writing,
                # even when desired visible stock is empty.
                with patch.object(od,'_fresh',return_value=native), \
                     patch.object(od,'_profile') as geometry:
                    with self.assertRaisesRegex(ValueError, "TM Case|reusable"):
                        od.rewrite_bag('odyssey', b'', b'', (),
                                       expected_sha='synthetic', expected_generation=1)
                    geometry.assert_not_called()

    def test_valid_od_stock_and_unknown_local_rows_unchanged(self):
        native = SimpleNamespace(pockets=pockets(((364,1),),((307,1),(328,1),(320,2))))
        with patch.object(od,'read',return_value=native):
            self.assertEqual(od.capture('odyssey',b'',b''),
                             ((('tm:GIGA_DRAIN','reusable',1),),
                              (('keys',364,1),('machines',320,2),('machines',328,1))))
        unknown = SimpleNamespace(pockets=pockets((),((320,2),)))
        with patch.object(od,'read',return_value=unknown):
            self.assertEqual(od.capture('odyssey',b'',b''),((),(('machines',320,2),)))
        self.assertEqual(fr.partition_bag(pockets((),((326,1),))),((),(('machines',326,1),)))
        unbound = SimpleNamespace(pockets=pockets((),(),((13,3),)))
        with patch.object(od,'read',return_value=unbound):
            self.assertEqual(od.capture('unbound',b'',b''),((('item:POTION','single-use',3),),()))


if __name__ == '__main__':
    unittest.main()
