"""Prevent divergence from the exact mixed-seven coordinator's input allowlist."""
import re
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KEYS = (
    ('firered', 'MIXED_FR_ROM', 'MIXED_FR_SEED'),
    ('emerald', 'EE_WALK_AVATAR_ROM', 'MIXED_EE_SEED'),
    ('ghost-grey', 'PAIR_GG_ROM', 'PAIR_GG_ACTIVE'),
    ('unbound', 'UB_WALK_ROM', 'MIXED_UB_SEED'),
    ('odyssey', 'MIXED_OD_ROM', 'MIXED_OD_SEED'),
    ('radical-red', 'PAIR_RR_ROM', 'PAIR_RR_BOOT'),
    ('heart-soul', 'HNS_WALK_ROM', 'MIXED_HNS_SEED'),
)
src = (ROOT / 'integration/mgba/xgba_tardis_coordinator.c').read_text()
rows = []
for i, (name, rk, sk) in enumerate(KEYS, 1):
    rom, save = [re.search(r'^#define ' + k + r' "([a-f0-9]{64})"', src, re.M).group(1) for k in (rk, sk)]
    rows.append(f'    {{{i}, "{name}", {16 if i == 1 else 32}u << 20, "{rom}", "{save}"}},')
expected = '\n'.join(rows) + '\n'
if (HERE / 'profile.inc').read_text() != expected:
    raise SystemExit('Profile pins differ: review coordinator changes before updating Android allowlist')
print('PASS_ANDROID_SEVEN_PROFILE_PARITY')
