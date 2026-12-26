import unittest
from xgba_tardis_fr_r32_abi import parse_nm, DATA, CALLBACKS

def symbols():
    lines = []
    base = 0x02000000
    for name, size in DATA.items():
        lines.append(f"{base:08x} {size:08x} B {name}")
        base += (size + 3) & ~3
    for name, addr in CALLBACKS.items():
        lines.append(f"{addr & ~1:08x} 00000010 T {name}")
    return lines

class ABITest(unittest.TestCase):
    def test_complete(self):
        syms = parse_nm("\n".join(symbols()))
        self.assertEqual(syms["CB1_Overworld"], 0x080f04c9)
    def test_missing(self):
        with self.assertRaises(ValueError):
            parse_nm("\n".join(symbols()[1:]))
    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            parse_nm("\n".join(symbols() + symbols()[:1]))
    def test_ram_out_of_bounds(self):
        s = symbols()
        s[0] = s[0].replace("02000000", "03007fff")
        with self.assertRaises(ValueError):
            parse_nm("\n".join(s))
    def test_rom_callback_drift(self):
        s = symbols()
        s[-1] = s[-1].replace("080f0568", "080f056a")
        with self.assertRaises(ValueError):
            parse_nm("\n".join(s))
    def test_overlap(self):
        s = symbols()
        s[1] = s[1].replace("02000008", "02000004")
        with self.assertRaises(ValueError):
            parse_nm("\n".join(s))
