import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import xgba_full_campaign_suite as suite


class DonorInputGate(unittest.TestCase):
    def test_content_not_just_header(self):
        data = bytearray(0xC0 + 64)
        data[0xB2] = 0x96
        data[0xBD] = (-sum(data[0xA0:0xBD]) - 0x19) & 255
        with tempfile.TemporaryDirectory() as folder:
            rom = Path(folder) / "fixture.gba"
            rom.write_bytes(data)
            pin = (len(data), hashlib.sha256(data).hexdigest())
            with patch.dict(suite.CAMPAIGNS, {"rocket": pin}):
                self.assertEqual(suite.verify("rocket", rom)["bytes"], len(data))
                rom.write_bytes(data[:0xC0])
                with self.assertRaisesRegex(ValueError, "not the pinned complete"):
                    suite.verify("rocket", rom)
                data[-1] ^= 1
                rom.write_bytes(data)
                with self.assertRaisesRegex(ValueError, "not the pinned complete"):
                    suite.verify("rocket", rom)
                rom.write_bytes(data + b"X")
                with self.assertRaisesRegex(ValueError, "oversized"):
                    suite.verify("rocket", rom)

    def test_requires_all_profiles_and_rejects_reused_path(self):
        with self.assertRaisesRegex(ValueError, "exactly the six"):
            suite.check_manifest({})
        with tempfile.TemporaryDirectory() as folder:
            rom = Path(folder) / "fixture.gba"
            rom.write_bytes(b"fixture")
            with self.assertRaisesRegex(ValueError, "different original"):
                suite.check_manifest(dict.fromkeys(suite.CAMPAIGNS, str(rom)))
