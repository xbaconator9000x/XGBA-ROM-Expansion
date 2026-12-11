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
- Beyond the opt-in Burned Tower battle, the source audit finds
  14 directly identifiable single-trainer scripts on the two routes adjoining
  Goldenrod. Route 35 shares a blocked outdoor seam with Goldenrod; its playable
  path goes through the original gatehouse (source map 22:6). The preflight
  verifies the gatehouse's reciprocal warps and exports private pages, with
  one shared 476-entry outdoor metatile dictionary and Bryan's field art.
  The warp transitions and battle are not yet wired. A connected-route battle
  must bind the original trainer roster,
  appearance and independent defeat flag, not reinterpret the donor ID as
  an Emerald trainer. Opening the stock Littleroot NPC conversation before
  departure is also a separate acceptance step not yet asserted by this runner.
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
The repo contains no donor ROMs, original dialogue, game graphics, saves or
extracted runtime pages.
