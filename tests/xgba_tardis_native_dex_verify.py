"""Exact native H&S/FR observed Dex union, actual native Save and cold read."""
from pathlib import Path
import argparse
from xgba_tardis_native_dex import *
from xgba_tardis_shared_transition import read_roster,native
p=argparse.ArgumentParser()
for k in ('hns_rom','fr_rom','hns_before','fr_before','hns_saved','fr_cold'):p.add_argument(k,type=Path)
a=p.parse_args();files=tuple(getattr(a,x) for x in vars(a));raw=tuple(x.read_bytes() for x in files);hr,fr,h,f,hs,fs=raw
verify_rom(hr,'hns');verify_rom(fr,'fr')
d=merge(read(h,'hns'),read(f,'fr'))
assert d==Dex(frozenset(NATIONAL),frozenset((1,16,155)))
hp=project(h,'hns',d);fp=project(f,'fr',d)
assert fs==fp and read(hs,'hns')==read(fs,'fr')==d and native(hs,'hns')[0]==native(h,'hns')[0]+1
assert read_roster(h,'hns')==read_roster(hs,'hns') and read_roster(f,'fr')==read_roster(fs,'fr')
# Independently change one redundant seen-copy bit with valid sector CRC:
# a checksum-valid but conflicting history must not be accepted.
_,sec=checked_sections(f,FR_LAYOUT);bad=bytearray(f);at,sid=field(sec,'fr',1,0x5f8);bad[at]^=1;check_crc(bad,sec,FR_LAYOUT,[sid])
try:read(bad,'fr');raise AssertionError('Corrupt duplicate accepted')
except ValueError:pass
assert tuple(x.read_bytes() for x in files)==raw
print('PASS_NATIVE_SHARED_DEX 11_seen_3_caught exact_FR_cold native_HNS_Save copy_conflict_refused all_original_inputs_immutable')
