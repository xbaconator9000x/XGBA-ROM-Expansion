# R99: one logical TM bag, origin-aware native transaction

R96/R97 proved the opposite consumption policies in separate native
teaching cases. R99 joins them into one authoritative ownership and
presentation transaction. No resident coordinator or UI code changed.

## Ownership and one logical bag

Each reviewed shared TM lot has its acquisition origin, original native
slot, original donor SHA and source pin, move semantic, policy and quantity.
For example, FireRed and Radical Red both have native item323 but the former
is single-use and the latter reusable. The precise R97 H&S original TM35
reusable correction is respected; other H&S TMs remain source-profile
references, not a new native finding. Keys/HMs cannot enter this TM ledger.

The presentation groups the same move into **one logical row**, preserving
exact reusable and consumable quantities and underlying provenance lots.
Default selection uses a reusable entitlement first, otherwise deterministic
consumable selection. A trusted host may explicitly select an owned origin
lot. All unsupported moves / destinations remain canonical escrow. The sole
verified native destination adapter scope here is TM35 Flamethrower on exact
RR 4.1 and exact EE 79dd4369. Thus H&S Roost and other worlds stay escrowed;
neither a new native UI nor universal cross-world native machine support is
claimed. Native physical row always represents **one selected entitlement**,
not the whole canonical quantity; it is not a new acquisition. A future UI
may render the canonical aggregate quantity and reusable availability.

## Prepare, apply and commit

1. `Ownership` is the trusted authoritative state; strict serializable
   `ownership_document` / `ownership_from_document` preserves lots, generation,
   prior receipt-chain fingerprint and exact per-world cached projection.
2. `prepare` verifies original donor, exact valid native Flash bank, selected
   lot, party/pocket geometry and destination cache. An already-present
   machine row with no registered world receipt refuses. Once a view is
   registered, only its exact saved SHA/generation/row is accepted; a stale
   old snapshot cannot mint the same TM again. Stage only the sole reviewed
   native machine entry and its required checksum (EE), not other pockets,
   story, trainer, or party. Existing regional RR TM Case must already be
   owned; no automatic container acquisition or cross-region key merging.
3. `apply_live` checks canonical generation/hash, exact pre-stage data and
   previous cached baseline, staged native Flash, reviewed recipient result
   and physical row. It uses the verified R96/R97 narrow teaching gate:
   RR clears the selected consumable projection after a successful lesson;
   EE restores the selected reusable projection after native consumption.
   It does not publish canonical ownership yet. Cancellation keeps both
   native row and exact origin counts unchanged.
4. Normal Save, independent cold Continue and `observe_cold` verify exact
   native result before `commit`. A single consumable lot loses exactly one;
   reusable lots stay unchanged. The preceding valid native bank remains
   unchanged, all other party records and checked inventory remain stable,
   including EE regional key pocket (pinned item/keys/balls layout), RR local
   keys, and trainer identity. The next generation and receipt-chain hash
   bind current state, plan, applied gate and independent cold result.
   Previous plans cannot commit against the new generation. Cancel may keep
   the unchanged staged checkpoint and still close the transaction.

Hashes bind content; they are not authorization signatures. The resident
host must supply authoritative state and actual independent native
observations and atomically publish native state + canonical ownership or
discard/roll back both. This diagnostic Save/cold commit does not imply the
future live host must force a player to Save after every teaching. It must
still verify native live receipt and consume exactly once, then reconcile
normal Save. The host must not resume gameplay during uncommitted gate, and
must safely refresh native menu cache. Region-local progression, arbitrary
native game changes/new acquisition, new recipient species/replacement move
slots, multi-machine pocket compaction, normal live updates of dormant cached
save receipts, real resident TARDIS travel and Android are not implemented in
this scoped adapter. If native current cache changed, refuse rather than
invent a fresh acquisition or lose ownership.

## Continuous canonical ledger proof, separate native sessions

The authorized exact prior private fixtures supplied genuine native
Cyndaquil records. Their diagnostic one-TM row was first removed (only in a
private staging copy) before handing the empty machine slot to prepare.
RR TM Case remained locally owned in the diagnostic fixture (seeded during
R75); no case was created by R99. The canonical test lots were fictional
entitlements, not actual purchases/pickups or actual inter-world transfers.

* Start gen20: RR reusable ×1, EE consumable ×2, FR consumable ×1, H&S
  Roost ×1. Prepare EE default chooses RR reusable, presents one native
  TM35 (616). Actual native teaching, guarded restore, normal Save gen2
  and cold Continue preserve RR reusable ×1 and both consumable lots.
* Carry that same canonical ledger gen21 to RR; select the EE consumable
  origin explicitly. Actual native teach, guarded removal, normal Save
  gen2 and cold Continue leave RR physical TM slot empty and debit EE
  2→1 only. Same raw native ID323 in FR remains independently ×1. Roost
  escrow stays ×1. Gen22 authoritative state has both world cache receipts.
* Revisit EE gen22: exact same already-registered saved native TM row is
  recognized as the cached view, no new item; the initial stale EE baseline
  is refused. Prior committed plans, forged base binding, forged cold
  receipt and unregistered physical row all refused. JSON state roundtrip
  preserved exact provenance and receipts.
* Separate no-reusable fixture: only EE consumable ×2 owned. Default RR
  selects EE's lot. Actual recipient-screen B cancellation, paused native
  guard, independent cold readback and commit keep quantities and physical
  projected row unchanged. No native Save or needless debit occurred.

This is chained canonical state across two separate native sessions, not a
seamless resident TARDIS trip, actual acquisition proof, or continuous
same-mon journey. Two original fictional Cyndaquil recipients were used;
all current native gate recipient limits from R96/R97 remain. No ROM, raw
save, audiovisual assets or private data are distributed.

Private reproduction:
```
PYTHONPATH=tools python tools/xgba_shared_tm_transaction_accept.py CORE RR_ROM EE_ROM R96_STAGED_RR_SAVE R97_STAGED_EE_SAVE
PYTHONPATH=tools python -m unittest discover -s tests -p 'test_xgba_shared_tm_transaction.py' -v
```
