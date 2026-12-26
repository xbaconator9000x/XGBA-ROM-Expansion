# R69 — native post-battle Ghost Grey → Radical Red resident return

This is a bounded native continuation from the exact ordinary Ghost Grey rival
save in R68, not a replay of the entire earlier trip or a general seven-game
transfer implementation. Both worlds are mounted and the destination is
prewarmed before the visible source journey. Source walks out of the laboratory,
boards its actual Pallet phonebox and selects Dimension: Kanto. The authenticated
destination 6/generation 1 request triggers the existing 618-frame resident
flicker/fade, followed by native walk-out at RR Pallet (20,14), with Gold retained
and no initialization or Continue between the request and arrival.

The R68 exact inverse projection is applied transactionally to both destination
live aliases and native Flash. Exact private input hashes and card identities
are pinned. Both worlds' old aliases are compared against their Flash before
mutation, and apply/readback failure rolls back the destination; scope is the
two exact source cards, not arbitrary species. The source's serialized CPU/PPU
state and Flash are checked byte-for-byte after the return and ordinary RR Save.

Native party/summary readback: Cyndaquil #155 Lv6, XP186, Blaze, no held item
(the Oran Berry was actually consumed in the Ghost Grey rival battle).
Ghost Rowlet is #252 in the destination's reviewed binding, Lv5, XP168.
Original canonical Ghost XP169 is in the suspended source; its RR XP projection
accounts for the one-point different level-five growth threshold. Cyndaquil's
original RR met location/level and OT/ID remain, and no unrelated progression is
ported. The real R68 native story heal restored HP and PP before this return.
No evolution, generalized dex, unsupported move, PC or other hacks are claimed.

Native RR ordinary Save advanced generation 3→4, SHA256
`0e121971745166a0460625eb88cd748ea2dddf39c2edd0e2e90a013072261237`.
A separate fresh native process cold-Continued this exact save, displayed
Cyndaquil and Rowlet, checked both native party aliases exactly and proved Flash
unchanged by viewing the summary. Actual native source and destination saves,
ROMs and rendered gameplay remain private; only source and input hashes are in
this repository. The private fixture is not distributed.

Reproduce with the exact R68 animation candidate and normal rival Save,
R65 RR cartridge and normal town save, and the R68 inverse projected save:
`xgba-ghost-postbattle-rr-resident GHOST.gba GHOST.sav RR.gba RR.sav PROJECTED.sav < tests/xgba_ghost_postbattle_rr_controller.txt`.
Use a new private output directory. Then run the existing native diagnostic
with the generated RR normal save and exact hashes, feeding
`tests/xgba_ghost_postbattle_rr_cold_controller.txt`.
The optional Python receipt test reads the two private directories through
XGBA_R69_RECEIPT and XGBA_R69_COLD.
