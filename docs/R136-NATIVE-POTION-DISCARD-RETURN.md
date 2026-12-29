# R136 — native Potion discard follows the player

Base R135 `374d6aed487335a27d2ea5b5705a31139e0e1b36`; exact final
owner generation29 `dd640fd9d3c0fce2db220f35f7a53447c600f08fcfebc99e625bbf11de2bf201`.
This is the genuine acquisition from R135, not a seeded replacement item.

## Actual native H&S inventory decrement

The player cold-resumed the ordinary R135 H&S Save at New Bark, walked
west towards Route 29, and encountered the native pre-starter story
guard ("It's dangerous to go out without a POKéMON!"), despite having
a shared own Quilava. We did not bypass the flag, edit HP, or add a new
unreviewed starter. Returning to the phonebox, the player opened the
native Bag, switched to Medicine and saw Potion ×1, selected Toss and
confirmed "Is it okay to throw away 1 POTION?". The genuine game said
"Threw away 1 POTION." The Medicine pocket became empty. This verifies
an inventory decrement via native Toss, **not healing or battle use**.

The ordinary native Save advances H&S gen7→8 and retains the exact
party bytes (own Quilava friendship60), all PC bytes (foreign Ghost
Rowlet boxed), original trainer, positions and regional keys461/874.
Flash `affc99b8f037f42ef7a945dbebfdaf2392400872da7f683e222fc58e898e0dbb`
is stable and an independent cold Continue snapshot is
`a3cd6b1dbcaed4460bc4b4829dd2b3026be7afc5f776921fb67d9b177b7bfbe3`.
The independently opened native Medicine pocket also has no Potion.
The canonical ordinary-save reconcile advances owner29→30:
`548e4b66d89d2a42cb0a6a3563afc424218e907b82ed3036c71e100ad119e70d`.
Its shared bag is empty; all local buckets and both dormant native
Flash mirrors are unchanged. This uses the same R135 registered cards
and native identity, not a new schema or escrow rule.

## Actual H&S to Radical Red native TARDIS return

In a fresh diagnostic host, H&S is the recovered active world, and
RR/Ghost are separately prewarmed and admitted through exact native
cold/boarding receipts. RR still holds its old dormant Potion ×1
(native item13, Items pocket). The new canonical owner is authoritative.
H&S native selection requests Radical Red, the paused destination
combined writer removes only the stale shared Potion projection
and updates its native checksum. Native party/PC and local custody
remain unchanged. Independent C projection guard authenticates the
actual target; rollback delta is exact. Target snapshot
`57a75245617a8de625ceeb520e7e6e0e4bd84a6b43c19b264dc3e3534a33942b`
and Flash
`1e507a7e9429cac8a960ea38db7ced545d1aab067fb1b1f0a366ae67ebc74860`
are read back before atomic owner31
`8ca5042a8ca94f7317be9b524204f94254ed01426a029a40c48e38ef0ea37f0f`.
The native midpoint freezes H&S, reuses the existing RR resident
context, and automatically walks out without boot, reset or injected
arrival controls. Ghost remains the same dormant context.
The player opens native RR Bag > Items and sees only Cancel; no Potion.

The first arrival's menu-closing input did not open the native Save menu.
No guessed Save was attempted. The affected transfer alone was replayed
from the immutable gen30 source. Candidate, arrival owner, arrival
snapshot and native Items screenshot were byte-identical. The corrected
two-Start/menu sequence produced a real ordinary RR Save, gen13:
`af3ad99efe8e6d4bf098bb58c5dc3cf10b4754919bb22eaf5934306a13af6201`.
Final owner32
`665d8064b39ef1764e03a607d23ea0f616bcbc32e7d02d246e5f5da59114a8b5`
and independent native cold Continue snapshot
`b721dbc0b321193cd24c178c8ab7da1f0a3b1ad1439bcdd86b6fcee20f32a65a`
verify an empty shared bag, unchanged own/foreign identities and
party/PC custody, and unchanged regional key ownership. No new
gameplay flags, arbitrary Pokémon cards or seven-world claims are made.

## Tests

`test_xgba_same_player_potion_discard` operates on the retained private
native captures instead of replaying gameplay. It checks exact ordinary
discard, stable/cold Flash and party/PC, refuses tampered cold/peer/
candidate and stale state, tests atomic-publication failure before
rename and the independent C destination guard against seven byte
tamper probes, then reconciles exact arrival and final native save.
`XGBA_R136_LIVE` points to the successful private return capture;
the R128 and R130 private fixture paths are reused. The native probes
and acceptance script are developer-only pinned receipt lanes.
No ROMs, save files, screenshots, audio or private snapshots are
published in this repository.
