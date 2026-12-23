import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import xgba_tardis_preflight as gate

class TardisInputGate(unittest.TestCase):
    def test_order_and_default_refusal(self):
        paths,rows=gate.available({})
        self.assertEqual(list(rows),['heart-soul','firered','emerald-expansion','ghost-grey','unbound','odyssey','radical-red'])
        self.assertFalse(paths)
        self.assertTrue(all(r['state']=='missing-input' and not r['travel_enabled'] for r in rows.values()))
        self.assertEqual(rows['firered']['label'],'Past: Kanto')
        self.assertEqual(rows['radical-red']['label'],'Dimension: Kanto')
    def test_no_unknown_or_reused_path(self):
        with tempfile.TemporaryDirectory() as root:
            file=Path(root)/'mock.gba';file.write_bytes(b'fixture')
            with self.assertRaisesRegex(ValueError,'unrecognised'):gate.available({'wrong':str(file)})
            with self.assertRaisesRegex(ValueError,'distinct'):gate.available({'firered':str(file),'radical-red':str(file)})
            with patch.dict(gate.ROUTES,{'ghost-grey':('Future: Kanto','Unreviewed',None)}):
                _,rows=gate.available({'ghost-grey':str(file)})
                self.assertEqual(rows['ghost-grey']['state'],'unreviewed-build-disabled')
                self.assertFalse(rows['ghost-grey']['travel_enabled'])
    def test_exact_bytes_and_mutation_refusal(self):
        with tempfile.TemporaryDirectory() as root:
            file=Path(root)/'mock.gba'
            data=bytearray(0xc0+64);data[0xb2]=0x96;data[0xbd]=(-sum(data[0xa0:0xbd])-0x19)&255
            file.write_bytes(data)
            pin=(len(data),hashlib.sha256(data).hexdigest())
            with patch.dict(gate.ROUTES,{'heart-soul':('Home: Johto','New Bark',pin)}):
                _,rows=gate.available({'heart-soul':str(file)})
                self.assertEqual(rows['heart-soul']['state'],'pinned-input')
                self.assertFalse(rows['heart-soul']['travel_enabled'])
                data[-1]^=1;file.write_bytes(data)
                with self.assertRaisesRegex(ValueError,'not the pinned complete'):gate.available({'heart-soul':str(file)})
