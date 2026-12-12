# Whole-ROM acceptance lane

The external-resource room fixtures are still valuable regressions. This
separate suite exercises six complete original donor cartridges instead of
replacing their native engines, scripts or data with adapted scenes. It runs
each cartridge in an isolated native mGBA libretro process. It then starts
fresh processes after the complete set has run, restores each native
checkpoint into its matching original cartridge, and compares repeated
input-driven LCD traces. All originals are rehashed after the suite.
Temporary emulator states are private and are deleted on normal shutdown.

Use private, locally authorized copies. Create a private JSON object whose
keys are rocket, hoenn, heart-soul, firered, unbound and monomyth, and whose
values are the six local paths. Never commit this file or donor material.

    python -B tools/xgba_full_campaign_suite.py --manifest /private/inputs.json --core /private/mgba_libretro.so
    python -B -m unittest discover -s tests -p test_xgba_full_campaign_suite.py

Pinned cartridges: Team Rocket Edition English 3.06, clean Emerald, Heart
& Soul 2.0.6, clean FireRed, Pokémon Unbound 2.1.1.1 and Pokémon Monomyth
1.2. Exact sizes and SHA-256 pins are in the tool. Impostor builds,
truncated inputs, duplicate local paths and unknown profile sets fail
closed. All six complete originals ran and reproduced their 90-frame
native trace after interleaved fresh-process resumption.

## What this does not prove

This is full **input coverage**, not full **playthrough coverage** or the
finished travel system. There is no in-game cross-ROM Fly in this lane
yet, no party or bag serialization between engines, no native Flash
interruption claim, and no claim that arbitrary callbacks from one game
can execute on another game's engine. The existing single-Emerald-engine
room stress route is not a substitute for this suite, or vice versa.

Next: a bounded Rocket-first switch through two intact donors using a
private session journal and exact, semantic party/bag adapters. Keep
campaign state in its original engine and only transfer the shared player
records that have validated round-trip mappings. On missing species, item,
or form compatibility, refuse the transfer and retain the previous
state instead of coercing or dropping the record. This is separate from
Flutter/desktop UI and separate from any ROM distribution.
