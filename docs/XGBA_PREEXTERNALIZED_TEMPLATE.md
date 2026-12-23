# Ready-to-edit pre-externalized Emerald starter template

First milestone: authored, linked, single-page indoor map grids in the reviewed
RH-Hideout Emerald Expansion 1.17.2 creator lane. This is not an empty-ROM or
universal GBA content migration. The base game's original maps, graphics, scripts
and engine remain in the cartridge. No ROM or third-party asset is included.

## Build, edit, play

Use Linux and the [pinned creator setup](XGBA_CEDAR_NATIVE_GUIDE_OVERFLOW.md).
Use the supported source and stock Porymap 6.3.1, without any ROM edits:

```sh
git clone https://github.com/rh-hideout/pokeemerald-expansion.git ../opal-starter
git -C ../opal-starter checkout --detach 79dd436920845ebc145577649de624f65298c209
python3 tools/xgba_porymap_linked_galleries.py ../opal-starter --galleries 32
python3 tools/xgba_creator.py build ../opal-starter ../opal-build-1 \
  --pre-externalize-grids --measure-resident
python3 tools/xgba_creator.py verify ../opal-build-1
python3 tools/xgba_creator.py setup-player
python3 tools/xgba_creator.py play ../opal-build-1
```

The authored template supplies Cedar Room and 32 genuinely linked galleries
with ordinary reciprocal door warps. All are editable in Porymap. These are
test rooms, not a claim to represent the complete intended game; the remaining
maps can be authored normally, within the reviewed scope.

Open the **project**, not the generated ROM, in Porymap. Save an edit to a room
grid. Rebuild to a new bundle folder using `--pre-externalize-grids`; omit
`--measure-resident` after the first sizing experiment. That optional flag makes
a real all-resident baseline link and is not appropriate once the hypothetical
resident ROM can no longer fit. Default `build` still performs automatic
capacity-driven spill, with no changes to its behavior.

The template mode requires every appended layout to be a uniquely bound
reviewed `MAP_XGBA_*` indoor map (not a shared layout, unlinked filler asset,
seamless connection, dynamic return or unsupported event/script). The 16 KiB
page and original EWRAM map-size limits are unchanged. It refuses changes to
native code or original script assembly that could introduce unreviewed direct
pointer access, and confirms each authored map script is registered exactly
once. Existing room-graphics options remain separate; this first milestone
measures grid relocation only. For normal modifications outside this scope use
the existing creator build while adapters are implemented and proven.

The measuring baseline uses native ELF load segment ends, not the padded
32 MiB GBA image. In pre-externalized mode the guarded all-spilled build is
the actual final link. The optional baseline is built from the same snapshot
with the full grids, using the same secondary art settings, before this link.
`overflow-proof.json` distinguishes actual baseline linked bytes, actual
external linked bytes, free ROM bytes and measured gain. Without a baseline,
the existing would-be footprint is explicitly an estimate.

Every grid is copied unchanged from saved editor data. The builder installs
the existing native ingress, map-copy/fallback and cold Continue guards in
an isolated build snapshot before replacing incbin data with four-byte stubs.
It refuses publication if the editor source changed or any externalized grid
continues to occur in the resulting ROM. Every sidecar entry is verified
against the ROM identity, exact length and digest before atomic publication.
The three bundle files are indivisible; keep the save local to its bundle.

## Resource and direct-pointer inventory

Audit against the pinned upstream source, not a claim that unrelated game
forks use the same addresses. The initial resource class is **only the
appended indoor map block grid**.

| Resource / original reader | Disposition |
| --- | --- |
| `src/fieldmap.c` `InitMapLayoutData` and XGBA fallback copy | Existing reviewed page lease, synchronous bounded row copy. Stubs eligible only after both native reader and fallback guards. |
| `src/fieldmap.c` `FillConnection` connected map grid | Direct `connectedMapHeader->mapLayout->map`. Retain seamless connected maps; discovery rejects both incoming and outgoing connections. |
| `src/decoration.c` `ClearRearrangementNonSprites` | Direct map grid access; keep secret bases and decoration maps resident. |
| `src/trainer_hill.c` floor generation | Direct grid pointer; stock Trainer Hill stays resident. |
| `src/battle_pyramid.c` `GenerateBattlePyramidFloorLayout` | Direct stock template array and floor-grid pointers; keep all of them resident. |
| `src/secret_base.c` `FindMetatileIdMapCoords`, `InitSecretBaseAppearance` | Direct grid scan on secret-base maps; keep resident. |
| XGBA resumed-map audit | A separate explicit native test witness; no ordinary call from creator gameplay. Do not use its ROM-fallback path for an already externalized grid. |
| Map header, IDs, dimensions, borders, tileset pointers, connection records, scripts, events, palette/metatile/attribute data | All retained. In particular `fieldmap.c` reads metatile attributes and palette pointers directly. |
| Tileset graphics, Pokemon/trainer graphics, sprites, animation sequences | Existing optional reviewed loader hooks only; do not use the map-grid policy to remove these. Direct and DMA paths must each be migrated before any corresponding resident copy is removed. |
| Save-block layout, Flash routines, RTC/time, flags, variables, map/scripts/warp logic, party/box structures | Retain native. No save expansion or format conversion. Native cold Continue has its separate guard; a missing pack locks recovery and preserves Flash. |
| CPU executable code, tables/function pointers, interrupt handlers, BIOS/HLE, memory-mapped I/O, DMA source lifetimes, audio/music driver and buffers | Retain native. Never redirect through a mutable page lease or request pages in IRQ/VBlank/HBlank. Deferred DMA must receive owned stable buffers. |

Do not blanket-externalize old assets, patch arbitrary ROM pointers, zero
resources, or interpret a valid page as valid game semantics. A new class
needs an inventory of all consumers, equivalent ownership/lifetime and
fallback design, exact source adapter, linked size measurement and native
positive/negative replays.

## Compatibility matrix (current scope, not a promise)

| Base | The current template lane |
| --- | --- |
| RHH Emerald Expansion 1.17.2 `79dd4369` | Only supported pre-externalization source pin and map format. Prior creator gameplay proof used the same source adapter and selective spill. |
| RHH FireRed/LeafGreen build targets | Existing source adapter has separate build targets; not this pre-externalized grid template. |
| pret pokeemerald | Historical native Emerald integrations are separate and pinned; this template does not accept that checkout. |
| Modern Emerald | Different source fork; requires an exact reviewed source revision, loader/pointer inventory and native tests. Unsupported here. |
| Heart & Soul | Distinct modified engine. Prior experiments are exact binary/fixture tests, not automatic map-grid relocation. Exact opt-in binary profile or reviewed source integration required. |
| Stock Pokémon Ruby, Sapphire, Emerald, FireRed, LeafGreen | Normal game execution and historical pinned Emerald/FireRed experiments are separate. No stock ROM-to-template conversion; no generic binary patch. Source schemas, save layout and relocation must be proven per title/revision. |
| pret pokefirered and pokefirered expansion forks | Separate pinned FireRed adapters and engine variants; no reviewed eager-grid relocation in this lane. |
| CFRU/DPE or combined binary hacks | Exact opt-in profile only after identity, pointers, relocated resource readers, flags/save format and native playback are reviewed. Not accepted by this builder. |
| Other binary hacks | Unsupported without a verified, explicit adapter. A modified ROM cannot be assumed compatible from its base game or file size. |

The provider protocol stays engine-independent: ROM identity, resource IDs,
bounded resource pages, hashes and validated destination. It is not extra
GBA working RAM.

## Evidence boundary

The original draft's selective overflow proof remains distinct from any new
pre-externalized template test. The latter must report actual native link sizes
and exact bundle verification, and separately mark authoring GUI, play,
missing/corrupt ingress and native Flash cold Continue as verified or not
verified. The headless replay in `evidence/cedar-creator-native` explicitly
selects the Cedar grid and passes the remaining verified resources to the
provider; all ROMs, saves, link products and captures stay private.

### Actual native link and replay result

The unmodified creator entry point built the 33-room starter project using
GCC ARM 14.2.1, binutils 2.44 and newlib 4.5.0.20241231. The full baseline and
external links succeeded against the same authored snapshot; both used the
existing 32 MiB memory window.

| Link result | Resident grids | Pre-externalized grids |
| --- | ---: | ---: |
| Authored linked grids in cartridge | 33 | 0 |
| Actual linked ROM bytes | 27,214,716 | 26,763,948 |
| Actual free ROM bytes | 6,339,716 | 6,790,484 |
| Sidecar payload bytes | 0 | 450,898 |

Actual net gain: **450,768 ROM bytes** (440.2 KiB). This is the linked gain,
not the sidecar size: stubs, alignment and the runtime guard have costs.
Both final cartridge files would be padded to 32 MiB by the original build.
All 33 original authored grid byte strings matched their own sidecar entries
and were absent from the externalized cartridge. The normal bundle verifier
passed the real output and refused both a missing pack and a one-byte
corruption within the Cedar record. Neither authoring source nor output was
modified for the negative cases.

With patched mGBA at `fd9dc5c2cbf234365068855851107e762fc6211b`, ordinary
recorded controller inputs started New Game from genuinely erased Flash,
entered Cedar, obtained exactly one Nest Ball and saved normally, retaining
the guide's claim flag. The native backup-map interior (338 bytes, one
unique read-only witness) matched the Cedar resource digest. A separate
emulator process then continued into Cedar with the same verified grid
and the Flash unchanged. Two new processes with the pack missing or a
corrupt Cedar byte each made four refused resource requests, retained the
same Flash bytes and displayed the recovery message in Littleroot:
“Map pack unavailable. Your save is unchanged.” Both had no matching
Cedar grid. The positive new-game replay had two successful requests and
15 ordinary unprovided optional lookups; the valid cold replay had two
successes and two optional misses. These counts are not full-map coverage.

To reproduce without a private linker map, apply the included witness patch
only to a disposable XGBA replay checkout, build the pinned mGBA headless
harness as in the creator guide, and run:

```sh
python3 evidence/cedar-creator-native/replay-template-scan.py \
  --bundle BUILT_BUNDLE --emulator PATCHED_MGBA --capture NEW_PRIVATE_DIRECTORY
```

This test scans for a correctly bounded native backup-map header and checks
its 13x13 interior against the verified Cedar digest. It does not guess symbol
addresses, patch guest RAM, or run a synthetic game loader. The original
linker-map witness is still available for more detailed coordinate traces.

**Remaining:** stock Porymap's actual GUI was not re-run for this new
template, although its normal editable JSON/map files are present and unchanged
after both native links. The earlier draft has separate stock Porymap edit/save
proof. This new native replay exercises Cedar only; it does not visit every one
of the 32 galleries or test a new custom sprite/asset class. The separate
graphical SDL player was not rebuilt in this check. No binary or save output
is distributed.

### Experimental shared Lab tile page

The opt-in `--pre-externalize-grids --pre-externalize-lab --measure-resident`
build routes the pinned Lab secondary tile pixels through a single 16,000-byte
page keyed to the original Birch Lab layout ID 58. All five pinned base Lab
layouts and reviewed authored maps using that tileset share the page. The
original indexed `data/tilesets/secondary/lab/tiles.png` remains editable
in Porymap; palettes, metatiles, attributes, scripts and map IDs remain native.
This pilot cannot be combined with individual-room art. It requires the
reviewed pinned source and refuses changed tileset declarations or unsupported
layout bindings.

The measuring mode links the same saved snapshot three times: all resident,
grids external, and grids plus Lab external. Only the last is published.
Normal entry and Continue preflight request the same shared page; invalid
bundles should be refused by the launcher. The native fallback is a valid
full-sized blank indexed sheet rather than an unsafe truncated decompressor
input. This is not a substitute for a verified map-transition policy.

### Shared Lab native link and replay
Rebuilt the exact recovered source on the pinned Emerald Expansion checkout
using GCC 14.2.1, binutils 2.44 and newlib 4.5.0.20241231.
All 66 focused tests passed. With the same 33-room fixture, actual linked
sizes were 27,214,716 bytes fully resident, 26,763,948 grids external,
and 26,760,100 grids plus shared Lab external. The new class gained 3,848
bytes beyond the prior grid template, for a combined 454,616 bytes reclaimed
and 6,794,332 free. The compact pack was 466,898 bytes.

Pinned mGBA controller replay from blank Flash reached Cedar, claimed one
Nest Ball, saved and cold continued. Native grid and the complete 16,000-byte
Lab VRAM digest matched. Missing pack, corrupt Cedar page, and independently
corrupt Lab page recovered to Littleroot without changing Flash.
A second disposable authoring fixture kept the original Birch Lab doorway,
gave Cedar a separate adjacent doorway, and changed exactly four palette
indices in the shared stock PNG. A normal bundle build preserved the edited
source; the edited page differed by two packed bytes. Native controller
entry into stock Birch Lab matched the entire edited 16,000-byte VRAM digest.
This verifies that one original-game room and the authored Cedar room load
the shared page. Walking out to Littleroot removed the Lab VRAM digest; walking back in
restored the exact edited digest, with cumulative Lab reads increasing from
2 to 4. Other original Lab layouts, script-directed transitions, Porymap GUI,
and SDL remain untested in this recovered checkpoint.
No ROM, art, sidecar or save files are distributed.
