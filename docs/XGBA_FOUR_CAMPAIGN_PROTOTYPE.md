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

## Remaining native acceptance

1. Add geographically correct campaign page backgrounds and start
   directly in the Rocket campaign rather than through the Littleroot bootstrap.
2. Adapt one short real opening event from each pinned source. Use the
   stock shared party, PC and bag under the Emerald engine. Allocate
   disjoint local flag/variable ranges with an explicit collision audit
   in the fixture builder, including save data and scripts. A starter
   grant must never overwrite a populated party or consume the same
   local story flag in another campaign.
3. Use real inputs to go Rocket -> Hoenn -> Johto -> FireRed -> Rocket.
   Prove native starter or encounter, item, PC, visit and local script
   state, then use the stock Save menu and a cold Continue. Refuse an
   unavailable destination without modifying the last good save.
4. Test an interrupted native Flash write separately: recover a complete
   old or complete new snapshot, never a mixture. Check the largest
   free heap block in a full-party run against the prior stress results.

No donor ROMs, extracted assets, scripts, data or saves should be added
to Git. Native faults are test-harness checks, not a cue to remove the
existing integrity or capacity gates.
