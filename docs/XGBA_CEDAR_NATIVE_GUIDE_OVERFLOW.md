# Creator demo checkpoint: resident Cedar guide, external layout
This preview supports the pinned Emerald Cedar Room fixture, not arbitrary Porymap projects. It combines the authored room with the automatic grid overflow builder and uses the existing guide validator (one static non-trainer with an ordinary native interaction script and an empty map-entry table). The script must be self-contained native game code; the prior external-gift-data glue is not added by this builder. Moving the guide in the saved Porymap project does not affect that split. The capacity measurement and spill planner externalise the block grid only. Native assembly retains the authored object metadata and script. Return/inbound warps must be explicit and reciprocal. Shared events/scripts, dynamic returns, seamless connections, coordinate/background events and active map-entry scripts are not supported.

Host regression verifies opt-in scope, grid-only stubbing, preserved authoring files, and refusal of unsupported transitions. Existing pack ABI and automatic spill order are unchanged. The prior native replay proof and remaining limits are below.

## Build the supplied editable fixture

This preview targets Linux with Python 3.10+, Git, make and the pinned
Emerald ARM toolchain and build dependencies (including libpng development
headers). The [Porymap 6.3.1 release](https://github.com/huderlem/porymap/releases/tag/6.3.1)
does not ship a Linux binary. Follow the upstream
[Linux build or package instructions](https://github.com/huderlem/porymap/blob/139eda9/INSTALL.md)
and verify the installed editor is stock version 6.3.1. From your XGBA
checkout, create the editable fixture once:

```sh
git clone https://github.com/rh-hideout/pokeemerald-expansion.git ../cedar-project
git -C ../cedar-project checkout --detach 79dd436920845ebc145577649de624f65298c209
python3 tools/xgba_porymap_overflow_fixture.py ../cedar-project --native-guide
```

Open `../cedar-project` in Porymap. If the editor asks for a game version,
choose `pokeemerald`. Filter for `XgbaCedarRoom`, edit the room and save.
From the same XGBA checkout, build:

```sh
python3 tools/xgba_creator.py build ../cedar-project ../cedar-build
```

Choose a new bundle folder for each successful build. The command enables safe
Continue recovery and automatically places eligible grids in the sidecar;
you don't select rooms to spill or edit the ROM. Keep `creator.gba`,
`creator-grid.bin` and `creator-grid.json` together. This creates the preview
bundle, not an emulator installation. After moving or sharing it, check all
three files from the same build:

```sh
python3 tools/xgba_creator.py verify ../cedar-build
```

The check is read-only. It reports the external room names and catches a
missing, mismatched, truncated or corrupted file before you launch. The same
check runs before a new build is published. The optional overflow proof
report is not needed to verify the play files. This does not test gameplay:
use the creator player below, not stock mGBA.

Porymap 6.3.1 [script actions](https://github.com/huderlem/porymap/blob/139eda9/docsrc/manual/scripting-capabilities.rst#L1915)
run JavaScript callbacks inside the editor. The
[exposed utility API](https://github.com/huderlem/porymap/blob/139eda9/include/scriptutility.h#L26)
doesn't provide a builder process launcher. This workflow uses unmodified
Porymap rather than requiring a fork or repurposing the external editor.

Move the guide to another open elevation-3 tile and edit a shelf to distinguish
the saved layout. The script gives one Nest Ball, sets the demo flag only if the
bag accepts the item, and does not grant a duplicate. The demo reserves
`FLAG_UNUSED_0x91F` from the pinned base; choose a dedicated unused flag if
porting to a different game. Save your edits before building and choose a new output directory outside the
project. The builder copies saved files to a separate temporary Git checkout;
it never writes measuring stubs or patches into the editor project. It carries
tracked source and new non-ignored files under data, graphics and sound, not
ignored build products. If saved inputs change during the build, no bundle is
published. Killing the build can leave its temporary checkout but not altered
authoring files. Concurrent builders for the same source are refused.

## Play the bundle

Build the player once from your XGBA checkout:

```sh
python3 tools/xgba_creator.py setup-player
```

It fetches the pinned mGBA revision, applies the XGBA patch, builds the SDL
player, and checks that it identifies as the right player. Everything goes
under `build/creator-player`, not your system directories. Linux needs Git,
a C toolchain, CMake, pkg-config, SDL2 and libpng development files. On
Debian/Ubuntu those are `build-essential cmake git pkg-config libsdl2-dev
libpng-dev`. No package installation is performed by the command.

You can run setup again to rebuild from the same checked source. If you
changed the cached mGBA source, setup refuses to overwrite it. Choose a
different `--build-dir` and use the printed play command. Use `--jobs 2` if
the default build is too heavy for your computer.

After each Porymap save and build, run:

```sh
python3 tools/xgba_creator.py play ../cedar-build
```

The launcher checks all three files and opens a playable mGBA window.
Arrow keys move, X is A, Z is B, Enter is Start and Backspace is Select.
Use the in-game **Save** and close the window before opening the same
bundle again. Progress stays in that folder as `creator.sav`. A second
window cannot open the same save at the same time. Each new build folder
has a separate save. Don't assume a save from one edited build will work in
another. Move the full folder, including its save, to keep playing the same build.

No linker map, replay keys, manual manifest or sidecar editing is needed.
This is a Linux source-build preview, not an installer, a Porymap plug-in
or support for unpatched mGBA or another game. The existing native provider
ABI is unchanged. Missing, mixed or corrupted bundles are refused before play.

## Windowed Emerald acceptance

The Linux play command was tested against a fresh creator build of the pinned
Emerald project (30 external grids, 408,658 bytes). Starting with a private
Littleroot test save, ordinary SDL keyboard input walked into Cedar Room,
collected one Nest Ball, and saved. The newest Flash generation moved from
Littleroot (10, 4) to Cedar (6, 5), with one Nest Ball and the claim flag set.
Closing the player and starting a fresh process loaded the same save, including
mGBA’s 16-byte RTC footer. Continue returned to Cedar, the guide said “You
already have your gift”, and the 128 KiB Flash payload stayed byte-identical.
This run did not use a linker map, a debug build or save states.

On separate copies of that exact build, the ordinary play command refused a
missing sidecar and a one-byte corruption in Cedar before creating a save.
The older blank-Flash New Game run used the separate developer harness;
windowed acceptance started from an existing in-game save.

### Player smoke test (no game ROM needed)

Build the player as above, then generate an original homebrew bundle with
ARM binutils on your PATH:

```sh
python3 evidence/cedar-creator-native/make-player-smoke.py ../player-smoke
python3 tools/xgba_creator.py play ../player-smoke
```

Green means the running GBA code read two verified entries at distinct compact
offsets. Press X: blue means the emulator delivered the key to the game. Red
means the guest failed to read a resource. Close the window normally. This
checks real native display, sidecar reads and keyboard input, not Emerald
Flash Save/Continue. The latter is covered separately by the native replay
below; don't treat that replay as an SDL test.

## Combined native replay (development only)

On the pinned Emerald base, the generated fixture with the resident guide
linked at **33,554,172 bytes** (260 bytes spare). The same measuring plan
estimated 33,962,712 bytes all-resident. It spilled 30 grids; Cedar's 338 bytes
were read from pack offset 408,320 / logical address 33,962,752 and checked
against the live native map buffer.

With ordinary mGBA key input, the guide awarded one Nest Ball. After native
Save and a separate process selecting Continue, the same room loaded and the
guide refused a duplicate. The completed Flash generation contained one more
Nest Ball and the now-set quest flag. Missing and corrupted packs both routed
to the safe Littleroot warning and left the complete Flash image unchanged.

The developer replay still needs extra test tooling; ordinary play does not. The temporary
build checkout is removed after publication, so a developer must separately
retain the linker map from the matching build before it is cleaned up.

The source-only replay tools are in `evidence/cedar-creator-native/`. Apply
its witness patch only to a disposable replay checkout before building the
pinned mGBA harness. Pass the resulting binary as `--emulator` to `replay.py`,
with the auto-spill output as `--bundle` and the Emerald linker map as
`--linker-map`. Running with `save.keys` from a known compatible Littleroot
test save at (10,4) into `guide-save` yields a private replay save. Run
`continue.keys` from that save in three new capture directories named
`cold-valid`, `cold-missing`, and `cold-corrupt`. For the last two, override
`--data-file` with a nonexistent path and a copy with a byte flipped within
Cedar's manifest-defined range, respectively; keep the manifest untouched.
Run `assert_replays.py` with the parent of those capture directories and the
original test save. Replay captures contain saves and stay local.

The `6b94c75` builder also passed a New Game replay from blank Flash, with
ordinary controls through the intro, the Cedar gift and native Save. The
saved Flash had exactly one Nest Ball and the claim flag set. Three new
emulator processes confirmed the normal Continue, missing pack and corrupted
pack outcomes above. The source-only command below reproduces that run;
it creates blank Flash locally and takes no seed save. The one-command
creator wrapper was host-tested separately. No fresh stock Porymap GUI edit
was tested in either replay.

```sh
python evidence/cedar-creator-native/replay-new-game.py \
  --bundle BUILT_BUNDLE --linker-map MATCHING_LINKER_MAP \
  --emulator PATCHED_MGBA --capture NEW_PRIVATE_DIRECTORY
```

The included key sequence has 34,106 frames. Its western approach to the lab
avoids the wandering NPC that can block the eastern walk.


## Stock Porymap save to live game

Using unmodified Porymap 6.3.1 (`139eda9`) on Linux, open the fixture and
paint the potted plant at zero-based Cedar Room tile (1, 10), replacing
metatile 0x202 with 0x22e. Save in the editor. The map block changes from
0x3202 to 0x322e, preserving its collision and elevation bits. In this
test Porymap also rewrote some shared JSON on save; review the project diff
before committing those incidental changes.

Run the same creator command on the saved project. The actual build linked at
33,554,292 bytes (140 bytes below 32 MiB; the output is padded to 32 MiB),
spilled 30 grids and passed the bundle check. The 338-byte Cedar sidecar
entry matched the Porymap-saved grid byte for byte. The pinned mGBA
replay started from blank Flash, loaded that exact grid into the live room,
granted one Nest Ball and saved. A fresh Continue loaded the edited grid and
did not grant a duplicate. Missing and corrupted packs returned safely to
Littleroot without altering Flash. The command-line verifier also identified
the missing pack and the corrupted Cedar entry before play.

This proves one saved Porymap edit round-trips through automatic overflow into
patched mGBA. It does not make unrelated project layouts spillable, launch
mGBA from inside Porymap.


A completed bundle appears at the requested path only after every file is
written and checked. An ordinary validation or I/O failure cleans temporary
files and leaves the requested path free for retry. A killed process may leave
a hidden staging directory, not a published bundle. Use a private output
parent on a local filesystem; do not create or modify that destination from
another tool during publication. Concurrent XGBA publishers running as the same
user are refused, including builds from different projects.

## Legacy option: Cedar's secondary tile graphics

For fresh projects, use [separate room art in Porymap](#separate-room-art-in-porymap) below.

This is a second supported external resource, separate from the automatic
grid spill. It is intentionally limited to the Cedar Room fixture and the
pinned Lab secondary tileset.

1. Keep Cedar on the Lab secondary tileset in Porymap. Edit and save
   `data/tilesets/secondary/lab/tiles.png` in an indexed PNG editor, using
   existing palette indices. Keep the original 128 × 256 indexed layout.
2. Run `python3 tools/xgba_creator.py build ../cedar-project ../cedar-art --external-cedar-tiles`.
3. Run `python3 tools/xgba_creator.py verify ../cedar-art`, then
   `python3 tools/xgba_creator.py play ../cedar-art`. If your player predates
   this option, rebuild it with `setup-player --build-dir PATH` pointing to a
   fresh directory and pass that player's path to `play --emulator`.

The builder converts the first 500 tiles to one 16,000-byte secondary page.
It packs the edited pixels outside the ROM. The isolated build restores
the stock Lab pixels in the ROM: other rooms that use Lab still look stock,
and the original tileset graphics remain available to the engine fallback.
Your saved PNG and Porymap project are not rewritten. The flags, map
collision, metatile definitions, palette selections and scripts still use
the original source machinery. Only tile pixels are external here, not
palettes, metatiles, sprites, or animation.

Without the flag, a saved Lab PNG is treated like every other normal ROM
asset and is not externalised. This opt-in does not make all graphic assets
spill automatically. The new player still accepts earlier grid-only
bundles. A missing or corrupt file fails verification before the launcher
opens the save. If no external resource provider is available, new entry
to the opted-in room is refused, and Continue with a save inside uses the
same read-only recovery route as a missing grid.

**Verification:** An indexed pixel edit produced exactly 16,000 bytes at
`rhh.s.0312.00`. The verified bundle contained real compressed stock Lab
fallback art, but not the edited 4bpp bytes. The normal 26,760,456-byte
native link retained its one map grid in the ROM. Pinned SDL mGBA read the
resource through the compact player when entering Cedar and rendered the
edited Lab wall and shelf tiles. A changed pack byte was refused before
creating a save. A separate unchanged grid-only homebrew bundle still
loaded its two pages in the newer player. No ROM, pack, screenshot, or
save is included.

### Separate sheet for the first linked gallery

The builder supports two reviewed rooms: Cedar and Gallery 0000. They
can be used separately or together. For the gallery option, generate the two
linked fixture galleries on the supported Emerald Expansion checkout
with `python3 tools/xgba_porymap_linked_galleries.py PROJECT --galleries 2`.
Keep the stock shared Lab tileset in the map layout. Save a **separate**
128×256, 4-bit indexed PNG in the project at
`data/tilesets/secondary/xgba-gallery-0000.png`. Use the Lab palette's
indices and leave the final 12 tiles transparent. The builder converts
the first 500 tiles to the one 16,000-byte sidecar page. It does not
change shared Lab artwork, the palette, or metatile definitions.

Run `python3 tools/xgba_creator.py build PROJECT BUNDLE --external-gallery-tiles`.
For both upgrades together, save Cedar’s edits in the Lab sheet and the
gallery’s edits in its separate PNG, then run:

```sh
python3 tools/xgba_creator.py build PROJECT BUNDLE --external-cedar-tiles --external-gallery-tiles
```

The builder captures Cedar’s art before restoring the stock Lab graphics
in its private build copy. The original project files are unchanged.
Each room reads its own keyed page; grid overflow stays automatic.
A two-sheet bundle requires the Linux SDL-3 creator player. To upgrade an
existing SDL-2 setup without overwriting it:

```sh
python3 tools/xgba_creator.py setup-player --build-dir build/creator-player-v3
python3 tools/xgba_creator.py play BUNDLE --emulator build/creator-player-v3/xgba-creator-player
```

The new player accepts existing grid-only and one-sheet bundles. The
destination needs its own graphics page before the warp or cold
Continue. This is not arbitrary tileset selection in Porymap.

Native check: a two-gallery build on pinned Emerald Expansion linked at
26,789,108 bytes with no spilled grids. The 16,000 authored graphics bytes
were not present in the cartridge. Replaying ordinary movement through
Cedar's left exit in patched headless mGBA rendered the new artwork at the
same position as the stock control, with 19,889 different native pixels.
Both variants used the same ROM and starting Flash file. With the
destination page unavailable the warp left the player in Cedar; a corrupt
pack was rejected by the player launcher before it created a save.
A second native replay walked four tiles farther into the gallery and
used its ordinary Start-menu Save. A fresh mGBA process received only
that Flash file and the bundle. Continue produced the exact same native
frame as after saving. With the gallery page unavailable, Continue
instead placed the player outside the lab and displayed “Map pack
unavailable. Your save is unchanged.” Both Continue runs left the
original post-save Flash content unchanged.

The gallery entry input is the first 23 lines of the [Cedar input
trace](../evidence/cedar-creator-native/save.keys), followed by
`64 16, 0 26, 32 75, 0 24, 128 30, 0 180` (button mask and frames).
For the Save witness append `64 60, 0 35` and lines 39–54 of that
trace. Use the existing [Continue trace](../evidence/cedar-creator-native/continue.keys)
in a new process. The native witness used an independently generated
indexed test pattern and stock Lab control, not art included in this repo.

### Native two-sheet check

One project linked with both options at 26,789,140 bytes before cartridge
padding. It produced a 32,000-byte pack with Cedar at physical offset 0
and Gallery 0000 at 16,000. Neither authored 16,000-byte payload was in
the cartridge, and four checked authoring files were unchanged. In
pinned mGBA using the actual SDL creator adapter with a headless
framebuffer, ordinary movement through Cedar into the gallery rendered
two separate sheets. Compared with stock art on the same ROM and
starting Flash, Cedar differed by 17,811 pixels and Gallery by 16,303.

With only the Gallery page absent, Cedar rendered identically and the
Gallery warp left the player in Cedar. With only Cedar absent, a fresh
Continue from a save inside Gallery still restored the exact same
Gallery frame as the full pack. With Gallery absent, the same save
instead displayed the recovery message outside the lab. All three
Continue checks left the Flash contents unchanged. A changed pack byte
was rejected before creating a save. No ROM, pack, save, or capture is
included.

## Separate room art in Porymap

For a disposable pinned project with the Cedar guide fixture, run
`python3 tools/xgba_creator.py setup-room-art PROJECT`. To prepare Cedar
and Gallery 0000 together, generate the linked galleries fixture instead,
then run setup with `--gallery` (replace PROJECT with your project folder):

```sh
python3 tools/xgba_porymap_linked_galleries.py PROJECT --galleries 2
python3 tools/xgba_creator.py setup-room-art PROJECT --gallery
```

Run setup once with Porymap closed. It starts each room with a separate copy of
the stock Lab tiles PNG and assigns a distinct secondary tileset. Edit each PNG
at the path printed by setup, preserving its indexed format, palette order and
128×256 canvas. Keep the last 12 tiles blank. Open or reopen PROJECT in stock
Porymap to view the edited art and place the existing metatiles. Save the map,
then run `python3 tools/xgba_creator.py build PROJECT NEW_BUNDLE` without the
legacy external-tiles flags. Keep shared Lab palettes,
metatiles and attributes unchanged; this preview does not export edits made to
those shared definitions. Don't assign these tilesets to other layouts.

The builder automatically recognises the room tilesets. In a disposable build
copy only, it replaces the two editor-only declarations and map assignments with
the stock Lab fallback. It places edited graphics pages in the pack and leaves
unmodified copies resident as stock. This does not change the automatic grid
overflow, save format or player protocol. The old hand-selected build flags
continue to work with legacy projects.

**Check the project diff after Save.** Porymap 6.3.1 can rewrite unrelated
project JSON. In the two-room fixture it reformatted layouts, reordered
some heal-location keys and dropped `name_clone` fields in the region-map
metadata. Those are editor changes, not required room-art settings.

**Editor and emulator check.** Upstream Porymap 6.3.1 (`139eda9`) loaded
both distinct art files under the named secondary tilesets. A build with
two edited sheets, without either legacy flag, generated exactly two
16,000-byte graphics pages and retained both map grids in the ROM. The
converted PNG bytes matched their respective pack records, not the
cartridge. With the same ROM, starting save and button inputs, replacing
both pages with stock art changed the native mGBA frame by 5,568 pixels in
Cedar and 5,310 in Gallery 0000. The check used the production creator
adapter in a headless mGBA harness, not the graphical SDL window.

Using the same tilesets, a paint click and Save through Porymap's native
widgets replaced Cedar's block at zero-based (1, 10) from `0x3202` to
`0x322e` (potted plant, same collision/elevation). Rebuilding from that
save with no flags kept both art records byte-identical and embedded the
new 338-byte grid exactly once. The old grid was no longer present. The
same mGBA inputs then showed the potted plant: only 173 Cedar pixels
changed, within its 16×16 tile. The Gallery replay was pixel-identical.
This exercises the saved editor map, not a source-side replacement of
the edited block. No game binary, save, art sheet, or capture is included.

### Choose your own room

Start from a pinned Emerald Expansion project without an existing room-art
setup. In stock Porymap, create and save an appended indoor room with a unique
Lab-based layout and reciprocal door warps to another map. Use an ID such as
`MAP_XGBA_MAPLE_OBSERVATORY`: the prefix is required, and the suffix starts with
a capital letter and may contain up to 40 uppercase letters, digits and underscores.
Start with no NPCs, scripts, coordinate events or connections in the room.
After setup you can add the dialogue guide below.
This is for the same single-page layout geometry as other supported rooms,
not an arbitrary tileset importer.

With Porymap closed, run:

```sh
python3 tools/xgba_creator.py setup-room-art PROJECT --room MAP_XGBA_MAPLE_OBSERVATORY
```

Edit the separate indexed PNG at the path printed, keeping the stock dimensions,
palette order and the final 12 tiles blank. Reopen Porymap to see the art, paint
with the existing Lab metatiles and save. Use the normal `build`, `verify` and
`play` commands. The builder uses the room's existing layout ID. It does not
rename the maps or require manually editing a sidecar. The selected PNG,
tileset assignments and source grid stay unchanged by the build.

Only one creator-selected room and at most two graphics pages in total are
supported. This setup is an alternative to `--gallery`. Cedar/Gallery bundles
still open without conversion. The renderer, save format, player protocol
and automatic grid-overflow rules are unchanged.

In the test project, Gallery 0000 was renamed and relinked as Maple Observatory
to exercise the new selector without changing its entrance geometry. Porymap
6.3.1 displayed the new sheet. A real paint click and native Save changed only
map block (40, 77) from `0x3202` to `0x322e`, an existing potted-plant
metatile. The normal build kept the saved 14,080-byte grid in the ROM and put
the sheet's exact 16,000 converted bytes in `rhh.s.0313.00`, not in the ROM.

With the production creator adapter on pinned headless mGBA, controller inputs
walked from Cedar (1:5) to Maple (75:0) and back. The in-game plant was visible.
Replacing just the exported tiles in an isolated control build changed 5,283
Maple LCD pixels and zero Cedar pixels, using the same ROM, starting Flash and
inputs. Removing Maple's art record left the player in Cedar on the same
entrance attempt. This tests one room, not general tileset support.

### Add a guide to the chosen room

After `setup-room-art --room`, open the room's **Events** tab in Porymap and
add one object. Choose an existing NPC graphic and one of the four fixed
facing directions. Set elevation to 3, both movement ranges to 0, trainer type
to None, trainer sight to 0 and flag to 0. Put it on an open elevation-3 tile
next to another open tile, not on a door. For a map named
`XgbaMapleObservatory`, set its script to `XgbaMapleObservatory_EventScript_Guide`
and save the map. If you use a different room name, change the label prefix
throughout.

Replace that room's empty `scripts.inc` with this small native script. The
room's script file should already be included once in `data/event_scripts.s`
as part of ordinary room setup.

```asm
XgbaMapleObservatory_MapScripts::
    .byte 0

XgbaMapleObservatory_EventScript_Guide::
    lock
    faceplayer
    msgbox XgbaMapleObservatory_Text_Guide, MSGBOX_DEFAULT
    release
    end

XgbaMapleObservatory_Text_Guide:
    .string "Welcome to Maple Observatory$"
```

Change the words, not the commands: use one or two lines of at most 28
characters each, with basic English letters, digits and punctuation. Use
`\n` between lines and put `$` at the end. Build and play as before. The
object and script stay in the ROM; the room's edited graphics can still load
from the pack. Nothing is added to the save format. Trainers, gifts, flags,
multiple NPCs, entry scripts and other event types are not supported in this
room. Cedar's separate one-time gift is unchanged.

In the Maple Observatory check, Porymap 6.3.1's Events editor created and
saved the guide at (39, 76). Its generated map header, warps and events were
byte-for-byte identical to the inputs used for the cartridge build. The
cartridge retained the guide and loaded 16,000 bytes of Maple graphics from
the sidecar. In patched mGBA, ordinary controller inputs entered from Cedar,
displayed “Welcome to Maple Observatory” after talking to the guide, dismissed
the dialogue and returned through the same door. Adding a give-item command
to the script caused the normal builder to reject the project before linking.
