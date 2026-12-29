# R138: ordinary wild damage and Potion healing

The exact private R137 H&S save was opened by native Continue, proceeded to
Route 29, and encountered a wild level-3 Sentret. In the ordinary battle
menu the player switched from shared level-16 Quilava to level-5 Chikorita.
Sentret's turn lowered Chikorita from 19/19 HP to 16/19 HP. Run succeeded;
ordinary native Save advanced the Flash bank 9→10. There was no injected HP,
battle state, flag, item, or Pokémon.

The player opened the native bag Medicine pocket, chose the Potion ×1 earned
from the lab aide in R137, then chose Use and Chikorita. The native menu
displayed that 3 HP were restored (19/19, capped at max; this does not claim
a 20-HP restoration when only 3 were missing). Medicine became empty.
Ordinary native Save advanced bank 10→11; an independent native cold
Continue reopened Route 29. Both ordinary native saves and stable RAM
snapshots are retained privately; the final cold snapshot agrees with the
entire healed save.

Canonical generation 34→35→36 tracks actual damage and healing as separate
chronological revisions, even though the healed card is byte-identical to
its original full-health card. The only native card deltas are byte30
(the observed damage header) and byte86 (current HP); they reverse exactly.
Shared Potion remains one after damage and is zero after use. The prior
Quilava, boxed Ghost Rowlet, PC bytes, both other native Flash saves,
trainer identity and local keys remain unchanged. Tampered receipts, stale
state, interruption before rename, and unsupported R/G destination
representations refuse. This remains a scoped, exact-profile native witness:
Chikorita has no reviewed Radical Red/Ghost Grey view, so no transfer is
attempted or claimed. No game ROM, recordings or private save is in the
source checkpoint.

SHA-256 receipts:
- Prior R137 owner: c6943994d95fda955690bf80824c83c47390f68e0097ae97fde5d68ba4b7ec4f
- Damaged native Flash: d0b5026f77bdefa8810b08f65bdaa223529293398db9b04a1fafa08a914b49a2
- Damaged owner: 3171d684d9771bc1181ceaa497895564803463e99f56083eb0c6f2de66d4fe59
- Healed native Flash: abc86ddc7509471bd5e68b2d3ecda57e2341e399a07c53b30c7fb84a5032ed68
- Independent cold native snapshot: a7892cf16c2cc6f1e2ed88864b711a86a7f67f398e2ba34c15093ccf0f85b269
- Final healed owner: 676115d74a12a808197735125c6be915da64022b9d1ffe78abb90a4873176171
