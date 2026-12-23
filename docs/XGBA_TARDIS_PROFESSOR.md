# The Professor: native New Bark introduction

Install the existing user-supplied TARDIS object into exact upstream H&S
source 167aa6d537b109bb229c231ddce4616974c4da71, then
`tools/xgba_tardis_professor_source.py HNS_SOURCE LOCAL_144x32_PROFESSOR.png`.
The art remains private; use the reviewed R3 local sprite ZIP, with the
original front/overworld spikes kept and backsprite-only refinement.
The native NPC uses nine 16×32 frames in native H&S order, a distinct
4bpp palette, a separate object ID 549 and native standard animation.
Map path validation checks the original metatile collision and all
existing object, warp, trigger and sign positions before edits.

The introduction triggers on a real exit from the player's house.
Native map transition schedules the one-time intro only near the house,
with an ordinary coordinate trigger as a fallback. The Professor
introduces himself, walks to (24,14), escorts the player to (23,14),
faces the phonebox and explains it. Player control resumes without
forcing a trip. The previously unused and source-audited H&S variable
0x40F7 records the intro. The existing New Bark story state stays
unchanged. Reentering the map places the Professor beside the phonebox
rather than replaying the scene. The exact actual source was compiled
with no ROM or art distributed (32 MiB local SHA
`89f9b26c57bfa20efb5c739aa4fcc5ee9e1a12a5b99af97224ea7e12937ca1ed`).

Native proof loaded the existing private original outdoor New Bark
checkpoint (active generation 2, position 20,12, intro state 0, regular
story state 2, party empty). Walked into the actual house and exited:
the Professor's greeting began immediately without an extra step,
real controller advances played all dialogue/movement, and native Start
Save committed generation 3 with intro=1, position 23,14 and original
story state 2, party still empty. A fresh mGBA process cold Continue
loaded the Professor at the new location; entering and leaving the
house again showed no repeated scene. Cold Flash unchanged.
Other normal map/time-related native counters may change; the authored
story event does not set unrelated flags. Actual ABI compiler offset
SaveBlock1.vars=0x1abc (ARM native -mabi=apcs-gnu); intro variable index
0xF7. This is a narrow native acceptance, not a completed full game.

```sh
python tools/xgba_tardis_professor_native.py hns HNS_PROFESSOR.gba mgba_libretro.so ORIGINAL_NEW_BARK.sav output
python tools/xgba_tardis_professor_native.py cold HNS_PROFESSOR.gba mgba_libretro.so output/native-saved.sav cold-output
```

The muted phonebox is a palette-only variant with the same shape,
informed by native Hoenn roof/wall tones. Actual Hoenn ↔ Kanto direct
trip with the muted variants passed with unchanged Flash.
