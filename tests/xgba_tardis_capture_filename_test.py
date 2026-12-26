"""Native LCD observer must never overwrite or abort on an existing receipt."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from xgba_tardis_coordinator_replay import Driver

class ReceiptDriver(Driver):
    def cmd(self, command):
        path = Path(command.removeprefix("shot "))
        with path.open("xb") as f:
            f.write(b"P6\n240 160\n255\n" + bytes(240 * 160 * 3))
        return "odyssey", 6, ["CAPTURED"], []

class CaptureNameTest(TestCase):
    def test_duplicate_name_gets_unique_immutable_receipt(self):
        with TemporaryDirectory() as d:
            output = Path(d)
            old = output / "boss.ppm"
            old.write_bytes(b"previous receipt")
            driver = ReceiptDriver(None, output)
            self.assertEqual(driver.shot("boss").name, "boss-attempt2.ppm")
            self.assertEqual(driver.shot("boss").name, "boss-attempt3.ppm")
            self.assertEqual(old.read_bytes(), b"previous receipt")

if __name__ == "__main__": main()
