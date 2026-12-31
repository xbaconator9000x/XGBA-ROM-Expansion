# Exact additional native world recovery (31 December)

The previously tested FireRed 1.0 (Kanto), Unbound (Borrius) and Odyssey
(Talrega) visual native cartridges were reconstructed from owner-local
originals and already-reviewed source recipes. The existing resident owner,
current core/session and admission registry are untouched. This is historical
runtime recovery, not a new shared cross-world owner transaction. No donor,
ROM, artwork, audio, private Flash or native capture is included.

Run `tools/xgba_recover_three_visual_worlds.py --help`. With the original
owner-supplied inputs, approved local 32×48 orange artwork and native GNU ARM
binutils 2.44 it verifies every intermediate identity before writing the
selected final private runtimes. Any wrong original, wrong resulting output,
duplicate world or existing output directory is refused. Recover any one
world with `--world`; the default is all three. No network access.

| World | Exact historical visual runtime SHA-256 | Exact original R51 native Flash SHA-256 |
|---|---|---|
| FireRed stock 1.0 | 707a5e8695e59315f98ffc245e4edb8518e2d8cb96faa47b56db2e2f3dc5429b | 4cdb8445ca1fed5639f5d7ad65795c5fff1867b5d69d35747f4e7a5b5e9fe116 |
| Unbound 2.1.1.1 | 0c5f0a5d4ba6124dd580fbae0011a944a7d692990c421da5e0679bf1b2f3bea6 | 6dcb8fd89a20019d8b0acd9663664902e219c4e380840c99a1fee29dc66d91e4 |
| Odyssey expanded bag | fab09cf4a20670294e9f02ebffc47bc731ce0909b38bd6f0792174d89727368b | 6fc6a53a79759904ef66f2262f325f0abe3568fe5bad1c77946ba358a4915efb |

All three recovered exact visual runtime/Flash pairs independently passed
fresh native modified mGBA cold Continue to the ordinary saved field, native
phonebox boarding, and unchanged full 128 KiB Flash before and after boarding.
No diagnostic warp, save edits, sidecar callbacks, other cartridge mount, or
new guest transfer was involved. The Unbound walk/visual runtime derives
from the verified normal walking-avatar story gate; the separately recovered
battle-avatar variant is a separate historical profile, not silently combined.
The Odyssey original derives from the exact supplied local expanded-bag UPS.

The historical coordinator's existing visual identities retain the above
fingerprints; the newer shared-owner registry still needs separate explicit
admission and native save/custody verification for these worlds. Do not pin
a different stock FireRed revision or substitute a known original ROM for
a prepared visual runtime.

Hoenn/Emerald Expansion remains incomplete. The retained EE-TARDIS dictionary
delta decoded against a stock Emerald input produces
72e028970cb7d0a56741b81d2bc322476754023908d03b62be8e8185eeae778d,
not the exact reviewed Expansion source-built tall, direct, walk or visual
runtime. It cannot be admitted. The historical recipe requires the precise
Expansion 1.17.2 source revision 79dd436920845ebc145577649de624f65298c209
and its original compiler/asset inputs, or a previously backed-up exact
prepared cartridge. The visual fingerprint is
84e1fc89b84c7b079ee7722352e4a517c7e005910c6470b450f71e3389c3f750;
the historical R51 first native save was recovered independently, SHA
c93b15a5c0935fc32edc86c3cd6bb002755dbb4892964849ba78edea9803cb88.
Stock Emerald is not an acceptable replacement.

`integration/mgba/xgba_recovery_visual_cold.c` is the source-only harness
used for the cold proof. Compile with the same includes, feature defines and
pinned patched mGBA static archive as `xgba-tardis-coordinator` (add the
coordinator source directory to the include path when compiling from outside
that directory). Then run it with the world route ID (1, 4 or 5),
its exact `*-present.gba`, the corresponding local R51 Flash seed and a new
private native-snapshot output filename. All data stays in a volatile native
core; the private snapshot is exclusive and no input is mutated.
