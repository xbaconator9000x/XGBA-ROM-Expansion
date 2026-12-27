# R89: native shared PC withdrawal, bag change, direct return

Base `0713e9df5a9e15bc366cf2a2b7cf64a13425c5a8`. The exact guarded
Ghost Grey course used in earlier joint native tests is unchanged. The
separate Rowlet-only Radical Red candidate reuses the same native slot, icon,
Gold and TARDIS pipeline without the unrelated Monomyth donor. This is an
additional explicit pin, not a replacement for the full R80 profile and not
an assertion of universal game compatibility. Stock rival is unchanged.
Build with `tools/xgba_r89_joint_pc_profile.py HNS GG RR ART TOOLCHAIN NEW_OUTPUT`
using the owner's exact donors and approved artwork. No cartridges, saves,
or native assets are distributed here.

- Original Ghost Grey: 2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c
- Original Radical Red: 679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f
- Guarded Ghost Grey: 3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4
- Scoped Radical Red: dbc70098167bf7eff8ee8d784fafa49a8a43ecca42c5691bedace4cca1d2a2cd

## New native witness

One existing resident coordinator process, two prewarmed native game cores.
Starting from the exact previously verified boxed R80 checkpoint, the actual
Ghost Grey TARDIS requests Radical Red. Commit generation 2, verified peer
Flash/EWRAM/RTC, 76 source and 139 destination live writes, boot/reset/input
injection 0. Gold walks out. Rowlet is in native Box 1 slot 2, imported
Quilava party 0, 10 Poké Balls. Walk through Route 1, flee two native wild
battles, enter Viridian Pokémon Center, open the real PC and withdraw Rowlet
through normal UI. Party shows both, box empty, normal save gen6 exact:
e5ec942aa76062cf7f47e286f4664839eb5eca771a0d824e550c1954cef7203d.

Walk back to Pallet Town. Native Toss reduces Poké Balls 10 to 9. Normal
Save gen7 74253675b65be8151114c4384fba24595633cb9b2792aacf3190af8d87ff9a7d.
Walking legitimately changes Quilava friendship 59 to 60. Board actual
TARDIS and choose Future Kanto. In the **same resident process**, commit
generation 3 Radical Red -> Ghost Grey, 0 source and 177 destination writes,
verified whole peer Flash/EWRAM/RTC and boot/reset/input injection 0. Gold
walks out. Destination native gen5:
64b45e9c2a7e08b9027fbfe5a1bcadf42aa2685be01f96b91fa9bdd4d3fabd0f.
Actual native party and bag show two cards and nine Poké Balls. Normal
Ghost Grey Save gen6:
116ef15ba1d8a7844dee3e665aa5e8289d430b973babcddc62fa10846af13d15.
Identical Flash after +240 native frames; RR suspended Flash remains exact
gen7 through the Ghost save. Both native parties exactly bound: Quilava
revision196 (friendship60) party0; original full encrypted 100-byte Rowlet
origin record party1. Zero occupied PC slots. Native Ghost local key68
remains x1. Poké Ball x9.

Separate independent cold native process, using exact saved Ghost hash:
native party LCD byte-for-byte identical to resident LCD
(7b6e3f335dcf73aeb9dccd0227257566981c7a7b1b5ae23a878f2a4b40644ff4).
Full 262144-byte EWRAM read verifies both complete live party records
at offsets 0x24284 and 0x255c0 and complete native PC at 0x29370. Flash
unchanged twice. Cold RAM SHA
7c5615d3512ebf8de928b189b510bf8e3c2e308ca6b2f2ed47b2ff241674d738.

## Exact scoped walking-friendship correction

Earlier exact record registry only recognized already witnessed +2 friendship
revision. R89 recognizes every monotone friendship value for the two exact
reviewed identities, preserving all other bytes (Ghost encrypted substructure
and checksum recomputed, RR party byte41 and boxed byte37 only). Existing
revision numbers remain stable. Semantic progression rank is explicit:
59 (rev0) -> 60 (rev196) -> 61 (rev1). Numeric ID is no longer an implicit
global progression measure. Other bindings retain their original rank
behavior. Duplicate owner checks and changed unknown bytes remain refused.
This does not claim arbitrary friendship decreases, new catches, different
held items, arbitrary evolution/XP/TM teaching, or support for other worlds.

Two focused R89 tests pass with the actual owner-authorized receipt inputs;
generic ledger tests 3 passed, 4 private-fixture cases skipped in that run.
Native coordinator and cold summary both built successfully. Previous accepted
tests were not rerun wholesale. This new witness verifies actual native
withdraw + bag toss + walking friendship + two uninterrupted transfers only,
not every PC operation or seven-world integrated campaign.
