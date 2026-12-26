# Opt-in reviewed native shared Pokédex

Two exact prepared local native ROMs: H&S 2943c31b… / FR d2e79569….
H&S original header 0x15c/0x160 native seen offset0x39c0; actual native
before/after Cyndaquil acquisition finds caught offset0x3a7f, 191-byte
array spacing. FR original header redundant seen offsets0x5f8/0x3a18
in SB1; actual native Pidgey acquisition confirms SB2 owned0x28/seen0x5c
52-byte arrays, both redundant seen copies byte-exact. National bit index is
species National number minus one. Refuse conflicting native copies even
with correct sector CRC. Native seen/caught monotonic OR only. Preserve
all unrelated bytes/checksums (except reviewed changed fields/sector CRC),
native mode/unlock, native story, party, bag, unknown native flags.
No automatic National unlock or cross-mode UI switching.

Reviewed National IDs are the eleven actually observed in prior native
Johto and Kanto runs (1,4,10,16,19,155,158,161,163,165,167). Actual Kanto
caught Bulbasaur/Pidgey, Cyndaquil caught in actual Johto native source.
Global merge eleven seen / three caught. Native H&S cold Pokédex shows
JOHTO Seen11 Own3, actual Pidgey regional No010 caught ball indicator
and native art. Actual native H&S Save increases generation13→14 and
merged flags persist, party/PC unchanged. Native FireRed cold Pokédex
retains Kanto regional mode, displays Seen5 Own2 (previous Seen4 Own2),
Caterpie No010 newly seen from original Johto history, no caught ball.
Full native FR cold Flash equals merged target exactly. Non-regional
seen/caught bits remain present in native FR bitset, no forced unlock.
This is species history: 3 caught species, separately 11 individually
owned Pokémon in prior native capture proof.

Opt-in coordinator bridge tools/xgba_tardis_shared_dex_transition.py
runs ordinary existing native saved-checkpoint bridge then applies this
native ledger to supported destination; unsupported campaigns retain
ledger but no native Dex writes. Legacy bridge unchanged. Exact actual
three guest-request H&S→FR starter/rival→H&S→FR replay independently
passed with --dex, ordinary native starter/rival seen Bulbasaur and
Charmander, caught Bulbasaur merged through all three trips and verified
canonical transfer. New native Pidgey + whole original seen history test
uses actual two native saves, actual H&S native save and FR cold boot,
independent stage; not a new full in-game catch-to-Johto guest-request
journey. Other five native profiles, complete National dex species set,
in-game swapping between all obtained dexes, Android still unverified.

Replay verification tests/xgba_tardis_native_dex_verify.py uses six exact
private fixture paths; no copyrighted donor/save contents included.
