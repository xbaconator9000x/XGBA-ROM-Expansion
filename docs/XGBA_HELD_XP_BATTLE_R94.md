# R94: actual native Radical Red held-XP reward, normal Save and cold Continue

R93's isolated CPU diagnostic measured the **stock** RR arithmetic branch
(150%). The full battle exposed that this branch is dormant in RR 4.1:
the actual expanded EXP engine runs at `0x091946ee` and applies an active
Lucky Egg factor of **25/10 (×2.5)**. Native CPU tracing during the actual
reward observed its held-effect compare at `0x09194996`, factor calculation
and reward output. This supersedes R93 for active RR battle behavior; the
isolated R93 proof remains an accurate record of the dormant branch only.

## Same private candidate, identical encounter, distinct native rewards

The exact R93 Ghost-origin Kinder Egg item alias remains distinct in native
RR slot375, while the original RR Lucky Egg is slot197. The candidate proves
the source-specific XP distinction in a real native battle rather than just
a standalone routine. Local Lucky Egg retains the existing expanded RR
factor; ordinary XP remains unchanged. All three cases use the same
candidate SHA `f57d85af98c180fd61e261ce70c13bc1db334a6261ff71eee1d25eb0c3a35890`.

The original private native RR starter fixture (existing fictional seed,
exact SHA pinned) was independently copied for each case. **Only** the
held item, the first move (native RR Thunderbolt), its PP, and the affected
native save-sector CRC were changed for the pre-battle diagnostic. The held
item and Thunderbolt were seeded, not acquired through gameplay or a TARDIS
transfer. The same native Cyndaquil PID485410070 started at Lv5, XP134. The
player walked toward the original rival interaction and fought the genuine
native Lv5 Squirtle species7, PID745341. The same input route beat the
opponent; there was no XP or stat fixture, enemy rewrite, event skip, or
post-battle save edit.

| Equipped item | Native starting XP | Native ending XP | Native earned XP |
|---|---:|---:|---:|
| None | 134 | 195 | 61 |
| RR Lucky Egg, ID197 | 134 | 286 | 152 (floor of 61 ×2.5) |
| Ghost Kinder Egg, ID375 | 134 | 256 | 122 (61 ×2) |

Both held branches naturally reached Lv7 and learned Ember; the ordinary
branch reached Lv6. The exact same candidate and opponent identity are
recorded in the source-only machine-readable receipt.

After each rival defeat, the native party summary was opened. All three
native summary screens were individually inspected: the held field displayed
**None**, **Lucky Egg** and **Kinder Egg**, respectively. Each branch used
the game's own Save and overwrite prompts, resulting in generation 2 from
the generation-1 fixture; the prior valid Flash bank was unchanged. The
ordinary Flash was then cold-loaded in a fresh native core (no savestate).
All three independently restored the exact party record's PID, species,
held slot, moves, HP, level and XP. Reopening each cold native summary
displayed the corresponding item label again. LCD hashes and normal-save
hashes are retained, not the protected media or Flash bytes.

## Exact expanded-engine handler

The exact expanded RR routine context is pinned before materialization.
The first hook at `0x09194716` executes the original held-effect row load
after the active native sanitized item ID. Only alias375 with actual
effect40 becomes an ephemeral stack discriminator 254 (absent from all
750 original native item table rows); it is not an item effect added to the
actual registry. No intermediate ordinary stack-load reads the discriminator
before the factor hook. The second hook at `0x09194994` selects 20/10 **only**
for the sentinel, restores effect40 immediately for the later native checks,
and preserves the original ordinary 10/10 and local Lucky 25/10 factor
conditions. The original 25/10 default instruction and the original
native reward arithmetic still execute. The dormant stock XP branch is
also unchanged. Exact native item identity, name, description, price,
icon/palette, and per-alias receipt are retained by the existing R93
private alias recipe.

## Reproduce

```sh
python tools/xgba_rr_held_xp_battle.py /path/to/mgba_libretro.so OWN_RR.gba OWN_GHOST.gba PRIVATE_RR_NATIVE_SEED.zip
```

With private LCD evidence (never published here), add
`--private-dir /existing/private/directory`. This is still a narrowly scoped
private candidate, not generic gameplay support for arbitrary item aliases.
Resident TARDIS handoff, automatic canonical bag allocation, acquisition,
held-item transfer and deployment remain outstanding. Do not enable
foreign portable held items simply because this one exact mechanic works.
The exact source origin receipt and candidate binding are ready to be
consumed by a future authenticated joint transaction.

No ROM, generated save, native game text or graphics bytes, battle video,
or audio was included or shared. All source-only test records contain only
identifiers, numerical results and hashes.
