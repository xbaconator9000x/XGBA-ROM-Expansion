# Three-world native XGBA journey

This opt-in Emerald fixture is separate from the normal RHH and Burned Tower
fixtures. It runs the three-world field transition in the actual game loop,
not a standalone map viewer. It is not a three-game campaign release.

## Verified route

In pinned native mGBA, controller input selected Fly from Littleroot into the
original Team Rocket Edition Burned Tower, interacted with the original
exorcist, rejected its second reward claim, used Fly to reach Heart & Soul's
original Goldenrod City, spoke to the original Youngster, and flew home.
Native Start → Save and a fresh emulator Continue preserved exactly one
Will-O-Wisp TM, the claim flag, and the native party bytes. Re-entering
Burned Tower after restarting refused the duplicate gift, with unchanged
Flash bytes. Pack-off native Fly refused before the first warp. There is no
stock emulator or physical cartridge claim.

The original Rocket intro, reward and repeat dialogue are fetched intact
and displayed by stock native script commands. Its foreign item/flag
effects are explicitly translated to a new TM51 and a fixture-specific
Emerald flag; the donor dialogue still calls the item TM72. Goldenrod's
original nine-byte talk script retains its original opcodes and text.
It receives only a bounded pointer relocation into authenticated EWRAM.
Both NPCs' graphic/palette resources are supplied by the external pack.
The Fly map uses reserved fixture slots, not a final region-picker UI.

## Optional map 2 battle fixture

With `--sajadi`, the same native route stops to battle Firebreather Sajadi
in Burned Tower (source map 8:2, local object 4). The test approaches him
by D-pad via the room's original walkable tiles and presses A to interact.
His original field art, portrait/palette and intro/defeat dialogue are
private provider pages. The portrait was checked against the original
Rocket Edition running in mGBA and against live OBJ VRAM and palette RAM
in the target. The registered Emerald trainer slot is independent of the
original numeric ID (source 751). His original party is Magmar Lv72,
Magcargo Lv73, Weezing Lv73 and Magmar Lv74. Empty donor move slots resolve
through the target engine's learnsets; the original field auto-approach
is not implemented. The harness uses an explicitly test-only strong lead.

The battle wins via the native Fight menu, returns to Burned Tower, flies
on to Goldenrod and home, and saves with the stock menu. Fresh-process
Continue restores the trainer defeat flag, the separate gift and claim
flag, and the exact post-battle party bytes. A pack-off run still refuses
the first Fly. The battle-enabled build links 245,416 B (93.62%) EWRAM.
The minimum sampled free and largest free heap block were both 8,252 B
in this run; the protected provider page is not counted as free space.

The sign-off path (`--signoff loss`) seeds a low-HP, low-speed lead for the
first attempt only. Ordinary battle input produces a native KO and blackout to
Petalburg. Healing and the return Fly are native, the trainer remains
undefeated, and the gift remains in the Bag. The rematch is won, then the route
continues through Goldenrod and saves at Littleroot. Cold Continue preserves the
party and both flags; talking to Sajadi again leaves the field unlocked without
another portrait load or battle. The minimum observed free and largest free
heap block were 8,252 B in both fights and 55,040 B during the final Fly. These
are sampled minima for this fixture, not bounds for larger parties or campaigns.

The missing-portrait test omits only the authenticated portrait entry. Starting
from the saved round trip, Fly refuses before changing maps, B gives back
control, and the 128 KiB Flash file is byte-for-byte unchanged. Battle start also
rechecks the portrait before waiting for the battle callback.

The native Emerald Building arena replaces the outdoor arena for this encounter
only. It is an indoor equivalent, not a pixel-identical donor background; the
map header and Fly behaviour are unchanged. The original encounter in mGBA
showed 37 fully black frames versus 35 in the target, so the transition was
left alone.

## Shared trainer Route 35 proof

The additional private fixture uses Heart & Soul v2.0.6 Goldenrod, its
actual Gatehouse (22:6), and Route 35 (0:17). Four native D-pad crossings
exercise both directions through the original door coordinates, with
landing tiles one step away from the reciprocal trigger. The 476-entry
outdoor metatile dictionary and both outdoor art banks are shared; the
gatehouse loads its own banks into the same working slots. The native shell's
Emerald tile animations are suppressed while the donor owns those slots, so
stock animation frames cannot overwrite its art; donor animation remains off. This is a
bounded adaptation of those crossings, not a port of the original map
script interpreter or all exits. Source graphics stay external.

Sajadi and Bird Keeper Bryan now share the same room/object lookup,
preflight, dialogue wrapper, battle start, portrait loader and defeat
observer. Separate source IDs and data rows bind distinct stock Emerald
trainer slots and persistent flags. Only the current room's trainer uses
the one external OBJ staging slot and text buffer. Bryan is original
source trainer 31 and uses the verified roster Murkrow Lv23, Pidgey Lv16,
and Pidgeotto Lv18. His 64×64 4bpp portrait and RGB555 palette matched
the original encounter's native OBJ and the imported target's live
OBJ. The Emerald engine supplies move resolution, AI, and battle
backdrop; the source encounter's rules are not transplanted.

The test walks from Goldenrod through the gatehouse, reaches Bryan by
D-pad, wins a real native battle, walks back through both doorways, Flies
home, saves and cold-continues. Both native defeat flags, one TM and the
post-battle party digest survive. The two-trainer build links 245,424 B
EWRAM (93.62%). These checks don't establish general support for all
trainer formats, sprite callbacks, tall-grass encounters, or original
campaign progression.

## Why this is not just another map

Rocket's room stores three background layers per metatile. Goldenrod stores
two and selects their priorities via attributes, and uses a different
primary palette split. The exporter normalizes both to the same three-layer
runtime representation, preserves movement collision/elevation bits, and
uses a single bounded staging buffer on native map entry. Until entry is
committed, the outgoing room's art remains active.

## Outstanding compatibility gates

- The route verifies a real interaction in each foreign world, not all
  NPCs, dialogue, original map exits, quests, callbacks or trainers.
- The Goldenrod source identifies a primary tileset animation callback.
  That callback, the other map events, and foreign field actions are
  deliberately not executed; the imported map is drawn correctly at rest.
- Original source events outside the two verified encounters and the
  exorcist/Youngster remain unported. Opening the stock Littleroot NPC
  conversation before departure is not yet asserted by this runner.
- The memory revision removes the two duplicate grid/NPC buffers by copying
  from an authenticated page into the existing native map buffer and sprite
  staging slot. The same Emerald build drops from 250,488 to 242,816 bytes
  of linked EWRAM (95.55% to 92.63%); the mGBA Fly, save, cold Continue and
  provider-disabled refusal regression gates pass. The battle-enabled
  runtime and sampled heap measurements are reported above.

## Private reproduction

Use xgba_tre_scene_preflight.py and xgba_tre_room_port.py for the pinned
Rocket source. Use xgba_tre_sajadi_preflight.py for the optional original battle resources;
pass --sajadi to the fixture builder and --sajadi <private-output> to the
native acceptance runner. Use xgba_hns_goldenrod_preflight.py for the pinned H&S source
and its exact NPC/text payload. Build the Emerald fixture with
xgba_three_world_fixture.py, then use xgba_tre_native_acceptance.py with the
private pack inputs, unmodified ELF from that build, and pinned patched mGBA. For the loss route,
add `--signoff loss --keep-flash <private-flash-output>`. In a separate
private input directory rerun with `--signoff missing --preserved-flash
<private-flash-output>` to test refusal from known-good progress.
For the shared-trainer route, run `xgba_hns_route35_preflight.py` and
`xgba_hns_bryan_preflight.py` with the pinned donor and build with
`--sajadi --route35 --bryan`. Pass the private Route 35 and Bryan manifest
directories to the acceptance runner via `--route35` and `--bryan`.
The repo contains no donor ROMs, original dialogue, game graphics, saves or
extracted runtime pages.

## Same-map trainer proof

The opt-in `--kim` fixture adds the pinned Heart & Soul Route 35 trainer
Kim (source trainer 321, object 1 at 10,38) alongside Bryan (source trainer
31, object 2 at 18,41). Local object selection and native opponent
selection are separate, and each trainer owns an independent native
defeat flag. Only the field graphics need separate slots while both
objects are in the room; text is loaded on interaction into one 256-byte
buffer, and the portrait is copied on demand. The shell assigns its own
local object IDs. The allocator here supports at most two field slots
per room, not arbitrary imported population density.

Use the prior private shared-trainer fixture with `--kim` when building
alongside `--sajadi --route35 --bryan`. Generate Kim's private sidecar
pages using `tools/xgba_hns_kim_preflight.py <source> <decoder> <out>` and
pass `--kim <out>` to `tools/xgba_tre_native_acceptance.py`. The repo
does not include the donor game, extracted bytes, saves, or a built ROM.

The acceptance route fights Sajadi, enters Route 35 on foot, fights Kim,
checks that Bryan has neither loaded a battle portrait nor been marked
defeated, then fights Bryan. Both external portraits match the live
graphics/palette. Back in Littleroot, native Save and a new-process
Continue preserve all three defeat flags, the original gift, and the
post-battle party. The feature-off branch still refuses Fly.

This fixture uses 247,768 of 262,144 bytes linked EWRAM (94.52%), up
2,344 bytes from the previous two-trainer build: one additional 2,336-byte
field-art slot plus 8 bytes of acceptance counters. This is separate from
free heap measured during battle: the smallest observed block was 2,892
bytes during Kim's battle and 8,252 bytes during Bryan's and Sajadi's.
These measurements are for this scripted playthrough; they are not a
capacity guarantee for more NPCs, other battles, or untested routes.

## Mixed-source trainer proof

Use `--kim --mixed` alongside `--sajadi --route35 --bryan` to build
the opt-in mixed-source fixture. It switches only Kim to:

- **Emerald:** native Picnicker overworld graphics and the native Protect move.
- **Heart & Soul:** authenticated Kim battle portrait and dialogue pages.
- **Team Rocket Edition 3.06:** the authenticated 36-byte roster record for
  Sajadi's level 73 Magcargo, from which the adapter decodes species and level
  at runtime. Emerald instantiates the Pokémon and supplies its artwork and
  battle rules. It does not copy the donor moveset or import arbitrary species.

Generate the private pages with
`tools/xgba_hns_kim_preflight.py <hns> <decoder> <out> --rocket <tre>`.
Use `--kim <out> --mixed` for native acceptance. The mixed manifest has
no field page for Kim; her live object uses Emerald's built-in graphic,
so Kim needs no second external field-art buffer. The acceptance asserts
Kim's live overworld object, a byte-for-byte H&S portrait and palette
match in video memory, and Emerald's battle script announcing Protect
from the opponent's level 73 Magcargo. The route also retains the normal
save/restart and independent trainer flag checks.

This is a bounded compatibility fixture, not a generic cross-game
Pokémon interpreter. The repository ships code and validation only; the
original games and extracted files remain private.

In the native check, the build linked 245,472 bytes of EWRAM (93.64%),
2,296 bytes less than the two-external-field-slot fixture. The least free
heap sampled during the mixed fight was 9,756 bytes. This is a different
encounter from the Tentacruel fixture, so the heap readings are not a
controlled memory comparison.

### Mixed-source stress and fault checks

Run the mixed route acceptance with `--mixed-stress-laps 16` for
64 native doorway crossings on one emulator instance. The first circuit
includes the normal battles; the next 15 revisit the shared rooms without
resetting or re-fighting. Each crossing checks exact destination and
position and requires zero live asset leases. Each added lap checks all
three independent defeat flags, the claimed gift and the live player lead.
The pinned one-mon fixture allows only a native walking friendship increase
and the matching encrypted-record checksum adjustment; every other byte
must match, including HP, PP and identity. The ending native Save and
fresh Continue still compare the exact final party fingerprint.

The measured 16-lap run made 1,125 additional successful provider reads
and no failed reads. Sampled minimum battle heap was 9,756 bytes for
mixed Kim and 8,252 bytes for Bryan and Sajadi. These were three battles
on the same circuit, not 16 rematches or a worst-case estimate. The
2,892-byte Tentacruel fixture remains a separate high-pressure result.

Run the same mixed acceptance command separately with
`--mixed-party-fault missing` and `--mixed-party-fault corrupt`. The former
omits only Kim's external Pokémon record from the assembled fixture; the
latter changes one byte while retaining the original manifest digest.
Each run makes three D-pad attempts at the northern gatehouse exit.
Route 35 refuses entry each time, movement unlocks, and the player
walks back to Goldenrod with the earlier reward, party and Sajadi
defeat intact. The expected provider rejection reason is verified on
every attempt; neither Route 35 trainer initializes, no lease remains,
and the initially blank private Flash buffer remains byte-for-byte unchanged.
No donor data is modified or distributed.

### Repeated native battle and blackout stress

For repeated **fights**, not just crossings, run the mixed fixture with
`--signoff loss --blackout-cycles 4` in place of the route-laps option.
The harness sets the test lead to 1 HP and 1 Speed before each losing
attempt, to make the intended opponent KO possible. All battle actions,
blackouts, heal checkpoints, Fly menus, and returns use the native game.
It restores the pre-fight Speed after the stock heal and never marks the
opponent defeated or advances the route by writing a flag.

The harness requires a new authenticated portrait load and a native
faint on each attempt, a healed return to Petalburg with the TM retained
and trainer undefeated, and the original Burned Tower path accessible
again. All re-entries must recover the same total free heap and largest
free block at the same checkpoint. It then wins against Sajadi and
fights Kim and Bryan before saving in Littleroot. Cold Continue must
restore the exact final party fingerprint, one TM/claim flag, all three
defeat flags, and the usual no-rebattle check for Sajadi. The
provider-disabled refusal remains part of the sign-off.

The result records per-battle sample counts, total free and largest block
minima, and the observed stage/frame of minimum free heap. That timing is
relative to the overworld trainer interaction, not an LCD video time or
a renderer performance measurement. The lowest sampled free heap in
this run was 8,252 bytes across the seven battles; each of the four
Burned Tower re-entries restored 87,840 free bytes in one block at the
checkpoint. This does not supersede the isolated 2,892-byte result from
a different Tentacruel fixture or establish a worst-case battle budget.
