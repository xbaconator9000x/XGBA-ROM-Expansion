# Native visual walkthrough: six direct TARDIS trips

Opt-in `--visual-resident MANIFEST.tsv heart-soul` launches one host,
six resident contexts (Johto, FireRed, Ghost Grey, Emerald Expansion,
Unbound and Odyssey), and the exact D revised-opening cartridge.
The user-visible session starts in original male Gold's New Bark opening
with the original empty-party native Flash. The five other native
contexts are genuinely loaded and boarded before activation; they
are not loaded at any visible transfer. No original Save or donor
is changed. The runtime only accepts the exact itinerary
Johto → Kanto → Ghost Grey → Hoenn → Unbound → Odyssey → Ghost Grey.

This is deliberately a **visual-only** demonstration. Each guest uses
its own original local native checkpoint; Ghost Grey uses its genuine
empty R52 native Save, rather than a foreign-mon populated R79 save.
Odyssey retains its native local starters, and Unbound retains the
original unescaped Shadow Base state. Shared party, item and story
progress transfer are not enabled or represented by this demonstration.
Normal shared modes and their custody semantics remain independent.

The native guest menu branch must acknowledge boarding and authenticate
the exact route/generation before a handoff. Both source and destination
Flash must be identical to their mounted originals. Each request uses the
native object-specific fade and a black midpoint to activate the already
mounted destination; then the native automatic walk-out releases input.
No title/reset/load/Continue, injected movement, post-production edit
or clipboard of frames across separate sessions occurs during a trip.

All five guest Gold walk cartridges use bounded, exact-pinned label
pointer relocation to 'Present: Johto'. Existing shared diagnostic ROM
pins are not broadened. The Ghost Grey raw R52 save still caches the
original direct script entry, so the visual ROM redirects only that
obsolete native entry to its existing reviewed walk script; no saved
position, template or story flag is rewritten.

Private inputs: the exact H&S revised scene from R83 (4e7b3afe…),
original empty-party H&S Save ed9c651a…, native guest originals and
the exact FR raw Save 4cdb8445…, EE c93b15a5…, GG 0eb8e500…,
UB 6dcb8fd8…, OD 6fc6a53a…. Recover the existing prepared FR Gold
walk candidate 63b07227… and exact EE Gold walk candidate dd9b627a…,
then run `tools/xgba_tardis_visual_guests.py --help` for local reconstruction.
Manifest rows are campaign name, local ROM, local Flash, tab-separated.
Never include any donor, derived ROM or private Save in a public checkout.

The independent command-only native replay given
`tests/xgba_tardis_six_hop_visual_controller.txt` and the continuous native
LCD recorder `tests/xgba_tardis_six_hop_visual_replay.py` each passed all
six native routes, automatic exits and local Flash checks. The latter
rendered one silent GIF of 2,038 exact sampled LCD frames; no separate
clips were joined. The command-only pass used no capture stitching.
