"""Optional private host test: never publishes owner inputs or their paths."""
import argparse
import ctypes as c
import hashlib
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('host_library', type=Path)
p.add_argument('manifest', type=Path)
a = p.parse_args()
lib = c.CDLL(str(a.host_library.resolve()))
lib.xgba_bundle_check_all.argtypes = [c.POINTER(c.c_char_p), c.POINTER(c.c_char_p), c.POINTER(c.c_uint)]
order = ['firered', 'emerald', 'ghost-grey', 'unbound', 'odyssey', 'radical-red', 'heart-soul']
rows = {}
for line in a.manifest.read_text().splitlines():
    if not line or line.startswith('#'):
        continue
    name, rom, save = line.split('\t')
    if name not in order or name in rows:
        raise SystemExit('Unknown/duplicate slot')
    rows[name] = (rom, save)
if set(rows) != set(order):
    raise SystemExit('All seven exact reviewed slots required')
paths = [rows[k] for k in order]
def fingerprints():
    result = {}
    for row in paths:
        for filename in row:
            with open(filename, 'rb') as f:
                result[filename] = hashlib.file_digest(f, 'sha256').hexdigest()
    return result
pre = fingerprints()
roms = (c.c_char_p * 7)(*[r.encode() for r, _ in paths])
saves = (c.c_char_p * 7)(*[s.encode() for _, s in paths])
slot = c.c_uint(99)
assert lib.xgba_bundle_check_all(roms, saves, c.byref(slot)) == 0 and slot.value == 0
saves[0] = saves[2]
assert lib.xgba_bundle_check_all(roms, saves, c.byref(slot)) == -3 and slot.value == 1
roms[0] = roms[3]
assert lib.xgba_bundle_check_all(roms, saves, c.byref(slot)) == -2 and slot.value == 1
assert pre == fingerprints()
print('PASS_EXACT_SEVEN_READ_ONLY_INPUT_GATE_NO_ORIGINAL_CHANGES')
