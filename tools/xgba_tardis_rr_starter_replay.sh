#!/usr/bin/env bash
set -eu
here="$(cd -- "$(dirname -- "$0")" && pwd)"
if [ "$#" != 3 ]; then
    echo "Usage: $0 MGBA_LIBRETRO_SO EXACT_RR_ROM NEW_PRIVATE_OUTPUT_DIRECTORY" >&2
    exit 2
fi
mkdir -- "$3"
repeat(){ for ((i=0;i<$1;i++)); do printf '%s ' "$2"; done; }
fresh="-900 s10 -45 a8 -150 s15 -60 a15 -180 a8 -24 a8 -23 a8 -24 a8 -24 a8 -24 -180 a8 -90 $(repeat 13 'a8 -42') -120 $(repeat 6 'a8 -35') s8 -25 a8 -60 $(repeat 8 'a8 -42') a8 -20 s8 -20 a8 -90 $(repeat 12 'a8 -65') $(repeat 10 'a8 -60') r24 -15 u29 -30 r26 -8 u25 -40 r9 -15 u9 -40 u10 -55 u8 -80 l9 -80 $(repeat 12 'a8 -55') d50 -25 d26 -10 l100 -10 d20 -40 d9 -120 r42 -12 u110 -45 r20 -10 u100 -60 r23 -10 u75 -80 r9 -30 u85 -100 $(repeat 22 'a8 -80') $(repeat 14 'a8 -65') d22 -10 r22 -10 u8 -10 a8 -120 d9 -14 r34 -30 u8 -10 a8 -90 u10 -24 a8 -160 ?repro-choice $(repeat 7 'a8 -66') s8 -20 a8 -65 $(repeat 8 'a8 -40') $(repeat 12 'a8 -85') s8 -60 d8 -12 d8 -12 d8 -12 a8 -70 a8 -900 ?repro-save %repro"
python3 "$here/xgba_tardis_rr_libretro_replay.py" "$1" "$2" "$3" "$fresh"
python3 "$here/xgba_tardis_rr_libretro_replay.py" "$1" "$2" "$3" '&repro -900 s15 -60 a8 -140 a12 -75 a10 -155 ?repro-continue a10 -155 ?repro-lab s8 -30 a8 -72 ?repro-party %repro-cold'

cmp -- "$3/repro.sav" "$3/repro-cold.sav"
python3 "$here/xgba_tardis_rr_party_witness.py" "$2" "$3/repro.sav"

# Move the berry from the same starter to the bag through the native party UI.
python3 "$here/xgba_tardis_rr_libretro_replay.py" "$1" "$2" "$3" '&repro -900 s15 -60 a8 -140 a12 -75 a10 -155 a10 -155 s8 -30 a8 -72 a8 -44 d8 -20 a8 -55 d8 -20 a8 -100 ?repro-take a8 -60 b8 -45 b8 -45 d8 -12 d8 -12 d8 -12 a8 -70 a8 -70 a8 -1050 %repro-taken'
python3 "$here/xgba_tardis_rr_libretro_replay.py" "$1" "$2" "$3" '&repro-taken -900 s15 -60 a8 -140 a12 -75 a10 -155 a10 -155 s8 -30 a8 -72 a8 -44 a8 -100 ?repro-taken-summary %repro-taken-cold'
cmp -- "$3/repro-taken.sav" "$3/repro-taken-cold.sav"
python3 "$here/xgba_tardis_rr_party_witness.py" "$2" "$3/repro.sav" --after-native-take "$3/repro-taken.sav"
