# Opt-in native compound battle

This private-fixture stress case runs in the pinned RHH Emerald engine.
It does not execute the four original donor engines in one battle.
It tests authored Kim on Heart & Soul's Route 35, not native Kim's full story.
The field actor uses Emerald Picnicker graphics, while exact H&S battle
portrait tiles and palette are compared against live OBJ VRAM. The engine
uses FireRed's Grass arena tiles, 64-by-32 text map, and 48-entry palette;
all three compare against the physical BG VRAM/palette.

| Incoming opponent | Normalized source record | Front pixels and palette | Executed move |
|---|---|---|---|
| Magcargo LV73 | Rocket Edition's original Sajadi record | Original FireRed | Native Emerald Protect |
| Tentacruel LV57 | Original H&S Kim record | Original Emerald, both graphics frames | Native Emerald Detect |

Both moves are test fixtures, not asserted as source roster moves. Graphics
formats and all original input and payload digests are pinned. FireRed's
1-frame Magcargo is duplicated into both destination animation frames;
Emerald's 2-frame Tentacruel data is retained. The loading function copies
directly into an engine-owned front sprite slot, not an arbitrary heap
address. The runtime host compares both visible sprites' complete 4bpp
tiles and all nontransparent palette entries, in order; it compares all
three fully rendered arena memory regions as well.

The independent move-animation format is not implemented here. The engine
uses the pinned Emerald `LaunchBattleAnimation` / `GetMoveAnimationScript`
dispatch and native animation callbacks/tags. A foreign move animation
would additionally need opcode/schema validation, closed callback/tag
relocations, and cleanup ownership, not just a move ID or raw pointer.
Arena *art* provenance is independently verified; arena entry/BG1 and move
animations remain engine-owned.

## Replay and results

Generate private pages with `tools/xgba_compound_battle.py` (pinned H&S,
Rocket, FireRed and Emerald originals and the pinned Smol decoder).
Add `--compound` to the previous `--sajadi --route35 --bryan --kim --mixed`
build and `--compound` to mixed acceptance. ROMs, page bytes, footage and
saves are private, not included here. The headless host captures only the
continuous mGBA LCD frames from Kim approach through field return.

The run verified both opponents in the same battle, and independent native
trainer flags after Save and fresh Continue. Largest free heap block while
Magcargo was loaded, while Tentacruel was loading and not yet visibly
present, and after Tentacruel appeared: 9,756 / 9,820 / 9,756 bytes
(3,856 / 166 / 4,876 frame samples at these three checkpoints). The overall
Kim sampler examined 9,653 frames. On field return 87,840 bytes was the
largest and total free block. This does not reproduce or explain the
historical 2,892-byte block reported in the earlier non-compound trace.
It does not guarantee those bounds for other moves, sprites, trainers or
formats. Six distinct source pairings are not claimed.

## Consumed front sprite beyond 128 MiB

Build once, then run the identical fixture and input script twice in separate
fresh private evidence directories using the same compiled ROM. Add
`--compound-far` only for the far replay. It moves one authenticated
4,128-byte Tentacruel front-and-palette page into the same seekable sidecar
at byte 142,606,592 (136 MiB + 256); the remaining entries retain identical
payload lengths and digests. The far pack is sparse and ends at byte
142,610,720. This is a seek-address and gameplay coherence proof, not a
claim of a densely populated 136 MiB pack.

The replay pins the mGBA fake epoch, advancing by emulated frames, because
the stock guest RNG seeds from its real-time clock. Nothing is written to
guest memory or saves by this clock control. Both near (33,781,092) and far
offsets were reported from the actual provider index; two whole guest reads
occurred within the battle approach/loading interval before the Tentacruel
OAM match in each run. The runner confirms actual active OBJ art, not just
an index lookup. Same native win, save and cold Continue in both runs.

`tools/xgba_compound_battle_compare.py NEAR FAR` confirmed 2,313 of 2,313
pixel-identical native 240×160 LCD captures, including the opponent switch
and field return. Sequence SHA-256:
`2018a47ab1d99f48449ce5b35423d18bd8f4e92185d2e931cf60975886804e84`.
Both runs reached the same 9,756 / 9,820 / 9,756-byte largest-free-block
bounds and 87,840-byte return. Do not compare the original wall-clock
traces for all-frame equivalence; small initial clock differences affect
number of successful Protects/Detects.

## One physical short read at the opponent switch

`--compound-switch-fault` is opt-in and one-shot. It does not mutate the
pack, ROM, Flash, or guest memory. The test arms the specific stock-Emerald
Tentacruel provider entry only after the first Magcargo art is already
observed in native OAM. Room and trainer preflight had already passed.
In the exercised far case, the file callback seeks to byte 142,606,592 and
returns 4,127 rather than 4,128 bytes once. The normal provider rejects the
length mismatch before its guest copy; every other provider read must
succeed. The guest falls through its existing engine-decompression path.

The host independently decodes the exact already-linked RHH Tentacruel
front and palette, checks they differ from the donor, and compares them
against the native visible OBJ tiles and colors. The provider page and
lease are both gone before that exact fallback appears. Detect still
executes, the battle completes with native victory and overworld control,
and all three trainer defeat flags persist through Save and cold Continue.
Cold Continue preserves both the player-party witness and the exact
committed 128 KiB Flash hash.

At the switch the fall back left 7,708 bytes both total free and largest
contiguous, versus 9,820 largest contiguous with external graphics. That
2,112-byte difference matches the original Smol path's allocation:
the linked mode-6 header describes 836 symbols and 421 low bytes, so
the decoder requests 2,094 bytes, the allocator rounds to 2,096, and
its block header costs 16. This is a code-and-measured-budget match,
not a cycle trace attributing every allocation. The post-entry battle
returned to 9,756 largest free and field control returned to 87,840
total/largest free. The 2,892-byte historic low remains unresolved.

## Native doubles pressure

Add `--double` to the private pack exporter and `--compound-double` to
both native fixture and acceptance. The only added contestant for the
player is a test-fixture Latios with Protect, along with the existing
Rayquaza. This gives the reserve a legitimate pressure window while a
second enemy remains live, rather than filling heap with ballast or
allowing both original opponents to faint in the same turn. The isolated
route verifies Kim's one native defeat flag and that Sajadi's and Bryan's
unrelated flags remain unset; it does not replay their already-proved
single battles. Rocket gift and authentic Johto transit remain in the route.

In this variant, Rocket's original Weezing record and FireRed Weezing
art/palette are independently authenticated pages in addition to the
previous roster/art. The native Emerald battle launches with four active
battler slots. All three expected moves are reached (native Protect,
Splash and Detect); the source is the fixture's chosen move manifest,
not the original trainers' movesets. FireRed Magcargo and Weezing
simultaneously match physical OBJ graphics and palettes. Negative native
OBJ origin coordinates are correctly treated as wrapping, so a partially
off-screen legal 64×64 sprite is not confused with an invisible one.

For fault testing, wait until *both* original fronts simultaneously match
live OAM before arming the one-shot native short read of the far reserve.
Weezing remains visible next to Tentacruel during the same faulted
replacement. The clipped read must not commit provider data; the exact
already-linked RHH Tentacruel front/palette is required in OAM, with no
resident page/lease before visibility. Victory, restored field input,
two-mon party checksum, only Kim's flag, and cold Flash identity all pass.

Observed in the faulted doubles replay: 35 peak physically enabled visible
OBJ entries (not a complete sprite-allocation waterline), 14,371 heap
samples; 8,252 / 7,708 / 9,756 bytes largest contiguous across opening,
replacement, and loaded reserve, respectively. At the fault minimum the
7,708-byte block was also total free, and the field recovered 87,840 bytes
total/largest. Linked EWRAM increased by only 36 bytes for the extra
trainer record (245,524 → 245,560 bytes). This verifies real concurrency
and a controlled recovery, not all move-animation resource formats or
the prior isolated 2,892-byte report.

The clean far doubles replay used the exact same ROM, manifest and
native inputs. It also passed with the original Emerald Tentacruel
art, peak 35 visible OBJ, and matching 2,985 captured frame count;
the first 1,474 sampled RGB frames matched before the fault became
observable. In clean doubles the opening 8,252-byte block was also
the overall minimum, while normal send-in had 9,820 bytes contiguous.
The faulted send-in reduced that corresponding block to 7,708 bytes.
After the reserve phase and field return the two heaps converged.

### Optional player-side backs and a real reserve switch

This is a private, opt-in test variant. Add `--player-back` to the existing
compound doubles fixture build, private asset export, and native acceptance
commands (export also still needs `--double`). The added manifest records
are three independent, authenticated 2,080-byte original pages: FireRed
Rayquaza back, Emerald Latios back, and Emerald Gardevoir back. For these
species the corresponding Nintendo FireRed/Emerald pages are byte-identical
to each other; donor choice does not imply a different design. All three
differ from the RHH guest's linked stock backs. The pack stores no new animation
scripts. The impact animation sampled here is the pinned RHH Emerald engine's
native Moonblast.

The replay presses the native Pokémon action and reserve menu. It verifies the
new active rear (and disappearance of the recalled lead) with the other three
validated OBJ tile/palette objects simultaneously displayed. It plays Moonblast,
restores the original lead through the same menu, finishes the actual native
trainer battle, returns through the earlier route, and verifies Save/Continue.
The host logs the first observation of each smaller Moonblast contiguous free
block alongside a separate total-free value and the raw free-block distribution.
The extra two menu transitions and a longer legal battle have a 1,690-iteration
bound only in this mode; older replays retain their existing limits.

Only after the clean case passes, repeat with `--player-back-fault`. One
card callback returns a true 2,079-byte short read for the initial Gardevoir
sendout, after two authentic player and two authentic opponent sprites
were visible. Before accepting the replacement, the host requires one
observed shortage, zero completed reads since entering the encounter for
that page, an engine-owned visible stock rear/palette decoded independently
from the exact linked fixture, three other unchanged authenticated art
objects, and a released page lease. A later genuine screen reload can read
a valid page; it must not be counted as replacing proof of the first fallback.
Neither case ships any sprite, ROM, save, raw hardware frames, nor packed assets.

Pinned regression floor: 5,708 B largest contiguous block, 8,220 B minimum
total free (different samples), and 87,840 B both total and contiguous on the
field after battle. While Moonblast was active in both paired runs, each low
had 144 B, 3,936 B and 5,708 B in its three free payload blocks (9,788 B total).
The earlier opponent-only doubles baseline was 8,252 B total and contiguous.
This observes heap fragmentation, not individual allocation/deallocation
lifetimes; it does not change the allocator. The full run rejects regressions
below the pinned baseline while allowing increases.

### Opt-in ordinary battle re-show allocation ordering

Append `--reshow-scratch-first` to the private player-back fixture build and
native acceptance replay (not the donor export). The adapter requires the
exact pinned upstream `reshow_battle_screen.c` hash and rejects drift. Only the
ordinary re-show orders its existing animation scratch allocs before windows;
Battle Arena retains its original order and has not been runtime-tested.
No allocator, capacity, residency, browser or default mode changes.

This gates the 9,820-byte simultaneous total/contiguous move window and the
8,252-byte whole-run floor. It does not claim a 12 KiB whole-run margin.
Use `--reshow-cancel-cycles 3` on a separate clean replay to require three
real Pokémon-menu cancellations, return to the action cursor with four exact
active arts, no reserve reads or page leases, and at least 9,820 B contiguous
after each cancellation. Only this repeated mode receives a larger bounded
replay allowance; simple and one-short-read clean/fault gates are unchanged.

### Experimental queue omission for exact local Kim fixture only

Optional `--omit-offline-fixture-link-queues` must be supplied to both fixture
and replay, with `--reshow-scratch-first`. The adapter requires the full pinned
upstream `battle_util2.c` digest and omits allocations only for the exact Kim
ordinary trainer double with no wireless or remote players. The optional
IS_MASTER bit is normalized because the ordinary entry sets it later.
Every other flags/identity combination retains both original allocations.
Native acceptance requires non-Link gameplay flags and both transport pointers
NULL with all four source arts active, plus normal battle and save checks.
Original controller source gates the direct link transport acknowledgement
and transfer dispatch on Link; receiver requires actual remote players and
Link-in-battle, and transport tasks are created only for Link. Recorded,
partner/multi, Arena and live-link flags are explicitly outside the fixture.
**No linked multiplayer positive runtime control was run. Do not use this
test fixture to recommend general non-Link enablement.**
