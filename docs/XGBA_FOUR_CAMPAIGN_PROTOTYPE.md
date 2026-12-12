# Four campaigns, one trainer: prototype

This builds on the mixed-source three-world native acceptance branch. The
first milestone was a host reference. The bounded native Fly circuit is now verified separately.
Start in the Rocket campaign, keep one party, PC, bag, money and Pokédex,
and preserve each campaign's visits, story flags, badges and quest items.
Rocket Kanto and FireRed Kanto have separate namespaces.

Run from the repository root:

    python -B -m unittest discover -s tests -p test_xgba_campaign_save.py -v

The four-world round trip fills a party, gets three distinct campaign
starters into the PC, carries the inventory back to Rocket and reloads
in a separate process. The same trainer flag identifier is used in
different worlds without leaking between them. A separate process is
killed after staging the save but before replacing the old one. The
previous complete save remains readable byte-for-byte. An unavailable
destination is rejected before the save changes. These are synthetic
fixtures. Checksum and atomic replacement are host-side only; do not
reuse this JSON as a cartridge save or claim native power-loss coverage.

## Architecture decision and precedent

[GBAXG](https://kittypboxx.github.io/GBAXG/#how-does-it-work) already
demonstrates a separate-ROM strategy using a modified emulator and
dynamic memory transfers across FireRed, Emerald and Crystal Dust.
Its docs note version-specific offsets, one shared PC box, and differences
in region-specific items and TMs. Useful as a behavioural precedent or
comparison lane; not evidence that Team Rocket Edition or Heart & Soul
can be plugged in. No GBAXG code is copied.

For XGBA, keep a single Emerald engine and authenticate donor resources
with the established sidecar provider. Retain Rocket as the start theme
and campaign identity; it is not the engine base. Do not transplant raw
donor structs or entire donor flag ranges. Assign explicit campaign IDs
and translate species/form, move, item and TM IDs by semantic identity
with per-build adapters; reject ambiguous or unsupported mappings.
Only an opening slice from each donor is in scope.

## Verified native Fly circuit

The opt-in campaign fixture uses real L/R and A inputs in Emerald's Fly
menu to change between Rocket Edition, Hoenn, Heart & Soul and FireRed
Kanto. The first entrance in each campaign is available before a visit;
the second configured Hoenn location, Oldale, refuses before a visit.
The region drawing is still the stock map for the current location,
not four geographic maps; the campaign and destination labels are real.

The private native run bootstraps with a test lead in Littleroot, then
flies to Rocket's Burned Tower and claims the original adapted
Will-O-Wisp gift. It then flies to Hoenn, Johto (Goldenrod), FireRed
(Pallet Town), back to Rocket and home to Hoenn for native Save. A
fresh emulator process restores all four visit flags, the existing
team fingerprint and the TM, without rewriting the saved bytes. A
provider-disabled replay refuses Rocket. Neither PC boxing nor a
power interruption during a native Flash write is demonstrated here.

FireRed map JSON is intentionally excluded from the Emerald build's
native map header table. A direct warp to its stock map ID crashes.
The fixture instead stages the pinned RHH FireRed Pallet Town 24×20
outdoor layout's original geometry, layer ordering, 4bpp graphics and
palette through the authenticated provider. An Emerald-native shell
supplies a valid header. Pallet connections, doors, starter scripts and NPCs are not included in this base mode. The other donor shells remain bounded too.

To reproduce, use the pinned RHH checkout and existing private
Rocket/Goldenrod pages from the three-world test. Add `--campaigns`
to both `tools/xgba_three_world_fixture.py` and
`tools/xgba_tre_native_acceptance.py`. Do not combine with the
mixed-battle or Route 35 flags. Run patched mGBA from this exact source
revision with the generated private ROM/ELF and native save. The
acceptance runner emits the three `PASS_XGBA_CAMPAIGN_*` lines and
actual LCD screenshots for claimed reward, travel and cold reload.

## Verified full-party Hoenn starter

The optional `--campaign-starter` (alongside `--campaigns` on builder and
runner) puts the existing outdoor Birch object near the Littleroot
landing. This is an adapted one-choice introduction, not the Route 101
rescue. The player uses the native A button and the Yes option, then the
stock `givemon` command grants Treecko and updates the Pokédex. Its own
Hoenn-specific flag is set only in the accepted party or PC branch.

The private run seeded six travelling Pokémon before any campaign
interaction and confirmed the starter event and PC slot were untouched.
Upon arriving from Rocket, the native Yes input sent Treecko to Box 1
without replacing any party member. The six-record fingerprint
`ad0483de`, the Treecko species read back from the first PC slot, its
caught Pokédex flag, the four visit flags, and Rocket's gift survived
the remaining flights and cold Continue. A cold in-game revisit to
Birch took his duplicate-refusal branch without changing the party.
This is native storage evidence, not a claim about general-purpose PC
migration or a complete shared Pokédex UI. The untested full-PC case
falls back to Emerald's no-room message without setting the claim
flag; the free-party-slot branch also needs its own runtime run.

## Verified independent FireRed starter

In builder and runner, add `--campaign-firered-starter` to the full-party
Hoenn starter fixture. The Pallet shell stages the real RHH FireRed Oak
overworld sprite and NPC white RGB555 palette alongside the map, reusing
the existing authenticated foreign-object slot. The native machine
compares the active object frame and palette to their buffers. This is an
adapted outdoor welcome and one-choice Squirtle gift, not all of Oak's
original lab scripts or rival battle.

Oak starts untouched after Hoenn's starter, uses native Yes/No and
`givemon`, and sets an independently audited FireRed flag only after
success. The run checks Treecko in the first PC slot and Squirtle in the
next, both caught bits, and the same six-member party across all four
campaigns. Cold Continue preserves both starters and Fly can return to
Pallet. Talking to Oak in that fresh process takes his duplicate refusal
branch without writing Flash. No FireRed source ROM, tile bank, sprite,
original script bytecode, or save is published.

## Verified independent Heart & Soul starter

Append `--campaign-johto-starter` to the three prior build/run flags to
use New Bark Town instead of Goldenrod as the Johto landing. The runner
also needs `--campaign-hns-rom` (exact original H&S 2.0.6) and
`--campaign-hns-decoder` (the pinned compresSmol decoder). The extractor
validates the whole ROM and known New Bark header for the 30×39 outdoor
map, plus the separate original lab's Elm object, nine frames and BGR555
palette. Native mGBA renders the exact map and verifies Elm's staged OBJ
frame and palette. His one-choice outdoor Cyndaquil offer is an adapted
event, not a copy of the original lab quest.

Actual menu confirmation checks Elm unclaimed while Treecko was already
boxed. Elm's native gift adds Cyndaquil to the second PC slot, sets its
caught bit and a different Johto claim flag. Oak later boxes Squirtle
in the third slot. The run compares the full six-member party before
and after, and after native Save and fresh Continue verifies all three
boxed starters, their caught entries, independent claims, four travel
visits and the single Rocket TM. It talks to Birch again and uses actual
Fly between FireRed and Johto for both Oak and Elm duplicate refusals.
The fresh process does not rewrite the save. Full Johto and FireRed
campaigns, original professor quest chains, and gallery/map art swapping
are outside this milestone.

## Verified native region artwork in Fly

Append `--campaign-map-art` to both builder and runner flags for the
full starter fixture. L/R changes the chart and selected landing, not
just the header. Hoenn and FireRed Kanto use engine art, while Johto
uses the exact chart, tiles and palette from the pinned private H&S
2.0.6 ROM. Rocket's Burned Tower is in Ecruteak, so its page uses that
same Johto geography with a maroon campaign frame and Ecruteak marker;
it is not original Team Rocket Edition chart artwork. Heart & Soul
instead marks New Bark Town. The initial page matches the active campaign.
The footer shows the campaign and region together and the visible
`L/R: Switch map` instruction. The only supported Rocket page is Johto;
Kanto and Sevii in Team Rocket Edition are not advertised as playable.

Native mGBA replay checked four distinct charts using LCD captures and
native art witnesses, then completed six flights, three independent
starter gifts, Rocket's one-time reward, and stock Save / cold Continue.
Unvisited Oldale still refuses travel and disabled provider still
refuses Rocket. Only the listed destinations are in this prototype.

## Verified interrupted native Flash recovery

Use the same arguments and add `--campaign-power-cut` with either
`1`, `12000` or `35000`. Each run first uses the stock Save menu in
Littleroot, then starts a fresh process and Continues. The full itinerary
changes the story claims, visits, PC and Pokédex. The harness accepts
the stock Save and advances real ARM instructions, cutting power
once enough bytes of emulated NOR have changed, before the guest
reports Save complete. It flushes the bytes present at cutoff and
exits without closing the emulator cleanly or completing the slot.

A separate fresh emulator uses the stock warning acknowledgement
where applicable and selects Continue. All three interruptions
restored the previous intact slot: only Littleroot visited, no
Rocket TM nor claim, no boxed starters or caught bits, and the
same six-member party fingerprint as the original. Recovery
did not modify the interrupted Flash file. The `0` control completes
the second native write and cold Continue loads all four visit bits,
the three boxed/caught starters, and the single Rocket TM, also without
changing Flash or the party fingerprint. This is a native
emulator test, not a guarantee about physical cartridges or other
storage-loss scenarios.

## Verified Rocket-first New Game fixture

Add `--campaign-rocket-first` to the map-art builder and acceptance
runner (separate from the power-cut mode). Empty Flash takes the
existing opt-in New Game route to the authentic imported Burned
Tower scene at Ecruteak, instead of passing through Littleroot.
The landing selects authenticated pages before committing the map.
This is a prototype start in a known Rocket scene, not Team Rocket
Edition's actual opening. It still uses Emerald's player avatar, and
the full party and Fly prerequisites are test-only.

Native mGBA proved immediate control in Burned Tower with only the
Rocket visit set and no Fly dispatch, then walked to the original
Rocket gift and took five real Fly trips through the four campaigns.
Oldale stayed blocked, all three adapted starter gifts went to PC
without touching the travelling party, and cold Continue restored
the complete route. Without the provider, the test falls back to
Littleroot rather than entering an unauthenticated map.

## Verified native Hoenn wild capture and cross-campaign carry

Add `--campaign-wild-catch` to both Rocket-first commands. After
the three starter proofs, walk from Littleroot into stock Route 101
and step through tall grass until the native encounter routine
pulls a wild Pokémon. Use the native Battle Bag to throw a single
acceptance-only Master Ball and decline replacing a party member.
No wild Pokémon is scripted or granted, and no encounter rate is
changed.

Native mGBA observed Route 101's enemy species and personality match
the deposited Pokémon exactly in PC Box 1 slot 4. Its caught bit was
set. Real Fly transitions to the Rocket map and back retained it and
the actual Will-O-Wisp TM from the Rocket gift. The six-member party
was unchanged by travel after legitimate battle experience. A fresh
stock Continue restored the same exact specimen and TM, without
rewriting Flash. All prior three starter, visit, regional artwork and
provider-off checks still passed. This is a bounded single-capture
test, not the entire Hoenn campaign.

## Verified Rocket Warehouse opening slice

The pinned English 3.06 donor's genuine Start → Save identifies
Rocket Warehouse (group/map `22:3A`, original layout 832,
24×21) as the first controllable map at (2,6). In the donor, walking
north through (2,5) plays the guarded step-back and dialogue. The
private extractor checks the complete donor hash, layout, offered
script subset and the known secondary animation callback, but never
copies or executes that callback. The authenticated text and static
assets are supplied as private sidecar pages at run time.

Append `--campaign-rocket-warehouse` to the Rocket-first native build
and runner, without `--campaign-wild-catch` or power-cut mode. The
runner additionally takes `--campaign-tre-rom` pointing at the exact
private English 3.06 donor. mGBA verified direct control at the
Warehouse start with no pre-arrival Fly dispatch, real Up movement
into the trigger, a step back to (2,6), the donor dialogue, and return
to unlocked control. Native loader requests and resource metadata
must all be valid. The harness records sequential LCD frames.

This is a static map plus one translated coordinate event. It does
not port the opening recruit crowd or cutscene, player avatar, music,
secondary tileset animation, remaining Warehouse scripts or an exit.
It does not change the default Burned Tower full-route acceptance
variant. No donor ROM, extracted resource, donor save or screenshot
belongs in the draft's source history.

## Remaining native acceptance

1. Expand the bounded Warehouse scene to its original actors, cutscene
   and outbound progression. The separate Burned Tower proof is not
   a substitute for the rest of the authentic Rocket opening.
2. Check the largest free heap block in a full-party campaign run
   against the prior battle stress results.

No donor ROMs, extracted assets, scripts, data or saves should be added
to Git. Native faults are test-harness checks, not a cue to remove the
existing integrity or capacity gates.

## Separately gated Monomyth and Unbound native landings

With the optional Monomyth and Unbound pages enabled, the native Fly
picker has two additional pages with L/R cycling. The previews are
generated from the hash-pinned donor terrain itself, not donor regional
town-map charts. Nothing adds the donor ROM, extracted pages, or native
recordings to Git. These options are off by default.

- Monomyth: Fly to Chamomile Town in Athanto (donor 00:00, 54×55),
  land at the original home's exterior egress (40,22), and walk under
  native input. Saving at (40,24) and opening a fresh emulator with
  the saved Flash preserved the party and campaign visit state. Native
  Fly back to Littleroot then passed. This is not the Monty cutscene or
  an import of the full opener. The extracted indoor geometry is not
  linked from this Fly landing.
- Unbound: Fly to Shadow Base (donor 04:0A, 33×25), land at its
  genuine first-control tile (1,2), walk to (1,4), save and cold
  Continue with the same party and independent visit state. This is
  an isolated private test fixture; the original exit and
  progression have not been ported. Do not enable it as a playable
  release.

The native acceptance path checks the real Fly picker, map-art witness,
landing, movement, stock Save, and fresh mGBA Continue. Both routes
preserved authenticated party contents and the expected distinct visit
masks (Monomyth 0x102, Unbound 0x202); physical Flash bytes did not change
during the subsequent Continue. A 16-byte RTC footer emitted by mGBA is
not part of its 128 KiB NOR data and is excluded from that comparison.

The stock Save panel displays CHAMOMILE TOWN / SHADOW BASE for the
matching native shell map group and number. This is a names-only
override; it does not register either shell as a stock healing or Fly
region-map entry.

### Shadow Base original door and test-only return

Native donor inputs from first control in v2.1.1.1 reached the Grunt
refusal at (18,20), before the portal tile (21,23). The donor coordinate
event keys off variable 0x5011 and value 3. The portal references donor
04:0B warp 3; the connected room is 35×25, layout 408, with a listed
return at (2,1). Actual forward transit after satisfying the donor's
story prerequisite has not been observed or imported.

The opt-in laboratory build instead puts a test sign near first arrival
at (2,4). The native XGBA TEST RETURN confirmation explicitly offers
to go to Littleroot Town. This sign is not the donor door, does not
touch Unbound progression, and is absent in default builds. Native Fly
remains unavailable inside Shadow Base.

### All six Fly pages in one native save

Run the existing private acceptance harness with --new-donor-check
all-six, both authenticated donor page folders, and the full map-art
fixture. The real input route is Hoenn (Littleroot) → Team Rocket
(Burned Tower, original exorcist's Will-O-Wisp TM reward) → Heart & Soul
(New Bark) → FireRed (Pallet) → Monomyth (Chamomile) → Unbound (Shadow
Base). It then chooses the labelled test return to native Hoenn.

At each landing, the harness asserts the correct source map/coordinates,
an unchanged full party, the exact visit subset, authenticated rendering,
and the Rocket TM/claim after it is earned. Saving at Littleroot and
fresh Continue preserve the exact six-campaign mask 0x31b, unchanged
party hash, TM and claim; physical Flash is byte-identical through the
fresh read. This tests one content slice per campaign, not whole games.

The two opt-in donor Fly overviews sample integer-size pixel blocks
rather than using fractional nearest-neighbor scaling. This reduces
terrain speckling without redrawing or inventing donor landmarks.

### Recruit and player-graphics Warehouse variant

When building the opt-in Warehouse scene, add --warehouse-actors-rom
with the same private pinned TRE English 3.06 ROM supplied to the
acceptance runner. The same donor resident in the provider supplies
an authenticated 5,536-byte object graphics page. The source-only
extractor validates dimensions, image pointers and exact palette tags.

The fixture spawns the 15 active actors seen at original first control,
using their source positions, facing and graphics, and uses the
original Rocket avatar's nine normal frames only inside the Warehouse.
Genuine mGBA input verifies the roster in the native object-event array,
then Up, original script dialogue, step-back and field control.
This is native Emerald execution with donor art and event semantics,
not a complete donor opening replay or a change of host engine. The
other nine donor records, crowd scripts and later movements remain
outside the slice. The alternate build linked at 95.02% EWRAM; it is
opt-in, not a justification for accumulating more resident object sets.

### Fly opening and shoulder-switch LCD regression

Campaign map-art variants no longer show stock markers, player icon or
stock footer while awaiting the initial chart. Initial entry and every
L/R switch hide layers and OBJ in VBlank, keep the physical backdrop
black, load the matching chart/windows/OAM, wait for two VBlanks and
idle BG DMA, and reveal the composed frame in VBlank. The initial
normal black fade is primed before reveal. Stock non-campaign Fly is
unchanged.

XGBA_NATIVE_FLY_FRAME_TRACE=1 on the all-six native acceptance captures
all 666 original LCD frames around its five openings and six swaps at
emulator frame rate. The LCD auditor checks the exact frame sequence:
the old build showed 126 stale-sage frames; the tested fix shows zero
stale-sage or partial-scanline frames. The six-campaign live and fresh
Continue checks still pass. This change does not replace the donor
landing art; Monomyth and Unbound currently have terrain previews.

### Authentic Athanto Fly chart (opt-in)

Add --campaign-athanto-chart when building the Monomyth-capable native
fixture; give the run --campaign-athanto-rom with its pinned private
Monomyth v1.2 ROM. The source-only adapter validates hash and native
chart resource checksums and places original 8bpp pixels on a native
text BG2 at original size. The guest footer overlays the donor's lower
UI rows. The cursor uses the verified Chamomile Town position (20,84).
The live LCD matched all 22,967 compared, unobstructed 5-bit chart
pixels against the original donor chart. Native Fly into Chamomile,
all six landings, the shared TM/party/save, and cold Continue pass.
The full-rate LCD audit still finds zero stale sage or scanline frames
across all five opens and six L/R switches.

Without the explicit native chart option, the old Monomyth local
terrain image is labelled Preview, not the Athanto region map.
Unbound remains a Shadow Base landing preview. No donor ROM or chart
bytes belong in the draft.

## Full Rocket cartridge Fly handoff (independent opt-in)

This variant is separate from the adapted Warehouse and six-region
map-shell test. Build with --campaign-full-rocket-hop, the campaign
map-art flags and no extra donor shells. Its native full-Rocket page
has no invented region or destination marker. The source acceptance
takes --whole-rocket-check plus the exact private destination ROM
and Warehouse Flash checkpoint when available.

The field sequence is physical native input: pick up a real Potion
item ball in Littleroot, view the source Bag, use original Save, then
open Pokémon, Fly, L, and A. The A action writes a one-shot versioned
mailbox request only when armed by the host after validating the full
TRE English 3.06 ROM and compatible empty Warehouse checkpoint. It
does not warp within Emerald or simulate the donor scene. If the donor
or compatible checkpoint is absent, the picker visibly refuses and can
be cancelled to the original field, with the source Potion retained.

The bounded single-host controller launches that input-driven source
acceptance, stages both Flash images without replacing their original
inputs, opens the exact complete unpatched TRE cartridge in mGBA,
performs native Continue, shows its own Bag, and performs native Save.
A separate emulator process cold-continues the result. Only then does
the controller commit a shared generation with an atomic pointer.
The source held exactly one earned Potion before and holds zero after;
the native target Bag holds one, survives native Save generation 1→2,
and is still visible after independent Continue. No party, money,
untracked items, progression flags or return travel are migrated.

The certified source fixture's first Items slot is 0x560 in sector 1;
TRE's true first Items slot is 0x4C0, not the earlier bulk diagnostic
slot 0x560 which native TRE compacted on Save. Both sides preserve
other bytes except the intended four-byte item entry and sector CRC
during staging. An unavailable/unpinned complete ROM, a wrong and/or
occupied target checkpoint or a missing native A request is refused
without writing a transaction. The smoke command is documented by the
--help interfaces in xgba_whole_rocket_transfer.py and
xgba_tre_native_acceptance.py; runtime requires mGBA libretro,
NumPy and Pillow for private native proof, not for the transaction
guards/unit tests. No ROMs, private saves or captures are distributed.

## Same-session ownership round trip via a real Rocket Fly move

This additional lab scenario uses a separate, genuine outdoor save, not
a teleport from the Warehouse. In untouched pinned Team Rocket Edition
3.06, select Rocket History, Season 3 (Johto), from the title, confirm
the native clock and play through the intro. That supplied scenario
opens outdoors in Celadon with badges and a Crobat that already knows
Fly. Native Pokémon → Crobat → Fly reaches the original Kanto chart;
select and actually fly to Saffron, then Save. The controller requires
that Saffron checkpoint's Items entry at 0x4CC to be empty; its first
three normal entries are not replaced. The earlier Warehouse scenario
remains separate and only uses its original slot at 0x4C0.

Run xgba_whole_rocket_roundtrip.py with explicit local ROM, save, ARM
compiler and mGBA libretro paths. Supply the real native Emerald
acceptance command after -- using --whole-rocket-check and
--whole-rocket-saffron. The version-pinned companion is assembled from
source into private ROM padding and hooked into the original Fly input
handler. Stock moves, prerequisites, destinations and A/B interaction
remain native. The companion adds an explicitly separate text-only
Emerald Home destination on L/R; it is not a Hoenn chart. With no host
mount it visibly refuses A and B returns to the stock chart. It cannot
expose Fly indoors or give the player the required move.

In the verified path, native Emerald picks up and saves the Potion and
selects the full Rocket page. A host process visibly cuts between
emulator cores; the original whole, unpatched TRE first cold-continues
in Saffron, shows the Potion in Items, performs a native Save, and
cold-continues again. The companion then cold-continues those same
Rocket Flash bytes and uses native Pokémon → Crobat → Fly → L → A.
The host arms only its versioned volatile capability, not movement or
game state. The request itself does not mutate Flash. The host stages
the return, independently cold-boots both resulting saves, and advances
the generation pointer only after their continuations. Final native
Items show Emerald has one Potion and Rocket has none, retaining its
three original entries. Emerald Flash restores byte-for-byte to before
the first flight. The bounded replay does not migrate parties or other
items, play the Warehouse-to-Saffron campaign, or offer a distributable
all-purpose game selector. No private ROM, Flash or replay data ships.

### Host process interruption at the return commit

xgba_whole_rocket_crash_acceptance.py runs the same physical-input Fly
test in a child coordinator twice. The child stops at the actual
CURRENT replacement: once before the rename, once after it returns
but before the following directory fsync. The parent sends SIGKILL,
requires exit -9, then launches a fresh recovery process. Recovery
ignores abandoned staging and trusts only the manifest and both exact
Flash hashes at the published generation. Each recovered Flash
independently cold-continues in its own native engine and opens Items.

Verified result: before replace, Emerald holds none and Rocket has
one Potion. After replace, Emerald has one and Rocket holds none.
Rocket's other three Items entries remained visible in both cases;
the original full ROMs and Rocket checkpoint were byte-identical.
This tests coordinator process death, not kernel/power loss or network
filesystems. The published source contains no checkpoint or capture.

## Three complete cartridge engines via native Fly (outbound lane)

xgba_whole_native_three.py adds the full original pinned Heart & Soul
2.0.6 cartridge as a third authoritative Flash image. It requires the
private genuine empty Medicine save in outdoor New Bark (20,12,
00:00), authenticated ROM-native section table and checksums, and no
newer partially valid save. The native Potion ID is 28 and New Bark's
tested slot is in Medicine at sector 1 +0xE28 (quantity key sector 0
+0xAC). It is not the Emerald Items offset. The only accepted delta is
the checked entry and its section checksum. That checkpoint was
prepared through original gameplay, walking outdoors, tossing the PC
Potion and saving through the native menu.

One input-driven itinerary: Emerald takes and saves an actual Potion
in Littleroot and selects the full Rocket Fly page. The controller
cold-continues the exact original complete TRE in native Saffron and
performs its original Save. The compatible version-2 companion then
opens that same Flash; Crobat's normal Fly menu exposes an explicit
text-only H&S Johto destination on L, while R still reaches Emerald
Home. Stock Kanto destinations remain unchanged. Native A on H&S
generates a versioned request only for that authenticated mounted
target. With Emerald mounted but not H&S, the new destination refuses
without a request or a Flash write. The hop cold-continues a complete
unmodified H&S core twice; original Medicine shows Potion x1.

Each commit atomically refers to all three full Flash images (including
the byte-identical inactive campaign), with exactly one tracked
Potion. Initial ownership is Emerald, then Rocket, then H&S. No
H&S-to-Emerald reverse Fly, party migration, general inventory sync,
new Lua/host selector, or GBA-native cartridge swap is claimed. The
host-mediated emulator core cuts are visible boundaries in the
replay. No donor ROM, save or captured art is included in the draft.

### Native H&S starter progression refresh

From the linked New Bark arrival, the native H&S worker’s hns-story-play
mode cold-continues the exact original game and drives the original Elm
research conversation, Cyndaquil choice and in-game Save entirely with
physical gameplay inputs. It loads no savestate and patches no flags.
The independently authenticated H&S embedded save layout declares flag
base +0x198C and party-count +0x238. Exact original starter acquisition
changes flag 0x0890 from clear to set and party size 0→1; the genuine
native Flash generation advances once and keeps Potion ×1.

xgba_whole_hns_story_refresh.py accepts that native Lab save only from
an authoritative onward H&S receipt, verifies the new story bit, party
count, map and generation, then independently cold-continues it before
publishing. The verified original Party shows Cyndaquil Lv5 and Medicine
still shows one Potion. The other two whole campaign Flash hashes remain
byte-identical, and previously failed staging is not authoritative.
This is a distinct early story checkpoint; the Cianwood badge and
actual native H&S return Fly are not claimed.

## Interrupted local content reads during Fly

Queued local donor activation runs before the destination location is
committed. If a destination resource can't be loaded, the game reloads
the origin. If the active external origin also fails to reload, it uses
the included Littleroot field instead of presenting a partially populated
foreign map. These checks do not change the separate whole-ROM handoff.

The native short-read witness uses the six-page build and the existing
private native acceptance command, but set `--new-donor-check monomyth`
in place of `--new-donor-check all-six`. Pass the same pinned donor inputs;
use a fresh private output directory for each case. The test-only
headless host can report a one-byte-short local read on exactly one
request. No changes to source ROMs, page bytes or production saves are
needed.

| Environment settings | Native check |
| --- | --- |
| `XGBA_TEST_LOCAL_SHORT_READ=1` | Refuse before dispatch, then retry on the same chart. |
| `XGBA_TEST_LOCAL_SHORT_READ=2` | Refuse at activation, regain the source field, then take the same flight successfully. |
| `XGBA_TEST_LOCAL_SHORT_READ=2 XGBA_TEST_LOCAL_WITH_GIFT=1 XGBA_TEST_EXTERNAL_SOURCE=single` | Begin with the native Rocket gift, refuse Athanto, restore Burned Tower with identical tileset VRAM and no outstanding leases, then retry. |
| `XGBA_TEST_LOCAL_SHORT_READ=2 XGBA_TEST_LOCAL_WITH_GIFT=1 XGBA_TEST_EXTERNAL_SOURCE=dual` | Also interrupt external origin recovery; use stock Littleroot and retry. |
| `XGBA_TEST_LOCAL_SHORT_READ=2 XGBA_TEST_LOCAL_WITH_GIFT=1 XGBA_TEST_SAVE_REFUSAL=1` | Use stock Save after the refusal; fresh Continue retains the exact party, Rocket gift and visit flags, never a false Athanto visit. |

These first tests cover reads **during queued activation**. The separate
checks below exercise the subsequent grid and tileset reads. The headless
test is opt-in and uses only disposable local saves. Keep donor images,
assets, extracted pages and Flash out of Git.

### Initial map load after Fly binding

A successful activation still has to load the real map grid and upload
both tile banks. The native local loader does not mark an incoming
donor visited until these copies have succeeded and the native background
DMA queue has drained. If a real read inside this load fails, the
loader abandons that frame before map draw, cancels queued background
copies, releases the transfer leases, and reruns the stock field load
for the restored origin. If the foreign origin fails its own reload,
the included Littleroot field is used.

The same private command above can test the actual post-bind read sites.
For each case use `--new-donor-check monomyth` and a fresh output:

| Settings | Interrupted read |
| --- | --- |
| `XGBA_TEST_LOCAL_SHORT_READ=3 XGBA_TEST_LATE_ART_ID=new.monooutside.grid.00` | Third request, writing the actual native map grid. |
| `XGBA_TEST_LOCAL_SHORT_READ=1 XGBA_TEST_LATE_ART_ID=rhh.p.0318.00` | Uploading the primary bank. |
| `XGBA_TEST_LOCAL_SHORT_READ=1 XGBA_TEST_LATE_ART_ID=rhh.s.0318.00` | Uploading the secondary bank. |

Use the same gift, external-source and native Save modes from the
activation test. In the late dual case, the second failure occurs
during the actual Rocket primary bank upload, after origin
reactivation itself succeeded. The check witnesses every frame after
confirmation for false visits or enabled destination control, validates
matching origin graphics and zero outstanding leases when applicable,
and retries the normal Fly route. The recovery Save/Continue and the
healthy destination Continue use the existing native Flash path. This
transaction is for the queued native local initial-load path, not
arbitrary callbacks, link/cable-club loads, mid-field refreshes, or
new read failures during a cold Continue.

The prototype uses 12 additional bytes of EWRAM for a native
`WarpData` origin and transaction state (242,928 of 262,144 bytes in
the verified six-page build). Both early and late rollback preserve
the native signed 16-bit source coordinates without the stock
`SetWarpDestination` helper's 8-bit argument truncation. Negative
source IDs or unset coordinates use the embedded stock fallback. No
map buffer or tile banks are duplicated.

### Cold Continue when an imported map is unavailable

A direct, local Continue from a known imported save uses the same
initial-load transaction, without changing the committed Flash. If its
first activation, grid read or tile upload fails, the game opens an
explicit recovery-only Littleroot session, does not award any new visit,
and explains how to restart from the saved location. Save is omitted
from the field menu, and the normal save writer rejects requests until
restart. This protects the authoritative foreign checkpoint; the
recovery session is not a replacement save.

The private native harness can create a real Chamomile save with the
earned Rocket TM using `XGBA_TEST_MAKE_REWARD_FLASH=1` and
`XGBA_TEST_LOCAL_WITH_GIFT=1` with the existing Monomyth run. Run the
same command with its own fresh output directory and
`XGBA_TEST_EXISTING_COLD_FLASH` pointing to that saved Flash. Set
`XGBA_TEST_COLD_LOAD_PHASE` to `normal`, `missing`,
`new.monooutside.grid.00`, `rhh.p.0318.00`, or `rhh.s.0318.00`.
For the failure cases set `XGBA_TEST_COLD_RECOVERY_EXPECTED=1`.
The harness reuses a disposable verified copy, never writes the source
Flash, and compares its physical NOR bytes after each fresh process.
It advances the native message and sweeps the Start menu in recovery.

Verified scope: the missing Chamomile resource registrations and each
actual grid/tileset read in direct local Continue; restored resources
resume the same saved position, visits, party, and earned gift. This
does not claim all original cartridge engines, forced native
Continue-warps, cable-club returns, or arbitrary scripts auto-saving.
The read-only latch uses the existing transaction's alignment padding;
the measured six-page build remains at 242,928 bytes EWRAM.
