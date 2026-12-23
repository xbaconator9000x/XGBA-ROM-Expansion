import os
from pathlib import Path
import struct
import unittest

import xgba_tardis_unbound_direct as tool
from xgba_tardis_direct_routes import choices


class UnboundDirect(unittest.TestCase):
    def test_routes_exclude_borrius(self):
        self.assertEqual([r for r, _ in choices(4)], [1, 2, 3, 5, 6, 7])

    @unittest.skipUnless(os.getenv("XGBA_UB_FIXTURE") and os.getenv("XGBA_ARM_TOOLS"),
                         "requires private local fixture and ARM tools")
    def test_exact_binary_and_original_data(self):
        base = Path(os.environ["XGBA_UB_FIXTURE"]).read_bytes()
        code = tool.request(Path(os.environ["XGBA_ARM_TOOLS"]))
        result = tool.build(base, code)
        self.assertEqual(tool.sha(result), "b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa")
        get = lambda data, off: struct.unpack_from("<I", data, off)[0]-tool.GBA
        table = get(result, tool.PTRS[0])
        self.assertEqual(table, get(result, tool.PTRS[1]))
        self.assertEqual(result[table:table+65*8], base[tool.TABLE:tool.TABLE+65*8])
        self.assertEqual(result[table+65*8+4], 7)
        masked = bytearray(result)
        for p in tool.PTRS:
            masked[p:p+4] = base[p:p+4]
        for header, local_id, x, y in tool.SITES:
            event = get(base, header+4)
            obj = get(base, event+4)+(base[event]-1)*24
            self.assertEqual((result[obj], *struct.unpack_from("<hh", result, obj+4)), (local_id,x,y))
            self.assertEqual(get(result, obj+16), tool.FREE+len(code))
            masked[obj+16:obj+20] = base[obj+16:obj+20]
        end = table+66*8
        masked[tool.FREE:end] = base[tool.FREE:end]
        self.assertEqual(bytes(masked), base)
        with self.assertRaises(ValueError):
            tool.build(base, code+b"bad")
        with self.assertRaises(ValueError):
            tool.build(base[:-1], code)
