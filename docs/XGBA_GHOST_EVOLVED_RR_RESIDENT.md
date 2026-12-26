# R73 — an evolved origin Pokémon travels back to Radical Red

This is a bounded native continuation from the exact R71 ordinary Ghost Grey
Quilava save and the exact R69 ordinary Radical Red prior save. The earlier
R71 evolution used a deliberately staged near-level test, not organically
earned XP from level6→15. No such campaign progression is claimed here.
The common resident coordinator and pair ledger are not changed by this
standalone witness.

The new scoped inverse projection reads both native origin party cards and
the verified Radical Red expanded evolution edge. It identifies the actual
Ghost slot441 as the evolution of the existing origin Cyndaquil card into
origin-native Radical Red species156, not a raw-ID alias or replacement of
some other Pokémon. The exact common level16 growth threshold XP2535 is
retained. The old RR catch metadata (Oak's Lab Lv5), PID/OT, nickname,
gender, nature, IVs, EVs, original moves Tackle/Leer and their PP, available
Blaze ability selection, and already-consumed held item remain. Friendship
59 and actual level16 stats HP48/48 are preserved. Rowlet's old RR card is
byte-identical; its canonical Ghost XP169 projects to RR XP168.

The actual native source and destination are mounted before the visible
journey. The previous RR normal Save spawns Gold at native Pallet (20,14);
the phonebox is boarded in the prewarmed resident destination. In the visible
Ghost world Gold walks from the normal lab save to the Pallet TARDIS, boards,
chooses Dimension Kanto, and confirms. The authenticated target6/generation1
request applies the exact new native RR card in both native aliases and Flash
transactionally, or rolls back on any readback drift. The 618-frame resident
flicker/fade is followed by Gold's actual native walk-out at RR (20,14),
with no title screen, initialization or Continue after the request. The Ghost
source core CPU/PPU state and original Flash remain suspended byte-for-byte.

The actual Radical Red party screen displays the same two Pokémon. Native
Summary shows Quilava #0156, FIRE, Calm, original trainer and Oak's Lab Lv5,
no held item, and native stats HP48/48, level16, XP2535, Blaze. The native
ordinary Save advances generation 4→5. A fresh native Continue then shows
the same three summary pages byte-identically, checks both 100-byte native
party cards at both live aliases, and leaves Flash byte-identical.

Exact private RR projected generation4 Flash SHA256:
`40d8644b427681789153244e09717b60db294c0005a9c381b0925dd521ab9ff6`.
Actual normal RR generation5 Save SHA256:
`8f1e89ed75e39b638dae2e9d55391e38c62ee2a76a359d4009e1c771f5501b04`.

Four focused source/proof tests passed. The actual images were individually
reviewed. This proves a native evolved species return, not general arbitrary
species evolution or a released coordinator. No native destination Dex caught
bit is explicitly assigned by this private party projection; broader shared
Dex entitlement and regional flags still require reviewed implementation.
Quilava's subsequent split evolutions, other learned moves, and battle are
not proven by this checkpoint.

## Reproduction

The private projection helper takes the exact R69 RR ordinary save, R71 Ghost
ordinary evolution save, original Ghost and RR donor files, and a new output
file. The generated projection modifies only the first party card and its
sector checksum. Build the existing integration CMake target
`xgba-ghost-evolved-rr-resident`. In a fresh private directory run it with the
exact R71 guarded ROM and normal Save, exact previously reviewed R65 RR
cartridge and R69 normal Save, and the generated private projection, feeding
`tests/xgba_ghost_evolved_rr_controller.txt`. The cold proof uses the ordinary
new native RR Save with the existing `xgba-foreign-rr-battle-diagnostic`,
feeding `tests/xgba_ghost_evolved_rr_cold_controller.txt`. Optional tests
consume exact local inputs/receipt directories via their XGBA_R73_*
environment variables. No ROM, native card, or game assets are distributed.
