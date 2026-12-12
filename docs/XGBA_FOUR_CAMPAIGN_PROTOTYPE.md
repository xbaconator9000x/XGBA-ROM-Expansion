# Four campaigns, one trainer: prototype

This builds on the mixed-source three-world native acceptance branch. The
first runnable milestone here is a **host reference**, not a ROM feature.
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

## Native acceptance milestone (not yet implemented)

1. Extend the existing native Fly picker: L/R pages the four campaigns,
   with a first-arrival exception and visited-only normal destinations.
   Leave normal Emerald behaviour intact with the fixture disabled.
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
