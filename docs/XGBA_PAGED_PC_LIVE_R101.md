# R101: native PC page switching in one mounted RR core

R100 established expandable logical storage and independently cold-mounted
physical windows. This is the next scoped native runtime step: one exact
already-reviewed Radical Red 4.1 scoped cartridge, PC-facing Viridian Center
field, one core mount, four live page requests, genuine native PC reopen,
withdrawal, normal Save and canonical reconciliation. No reset, title screen,
load/Continue or core replacement between commands.

## Exact host command, not yet a player UI selector

The trusted diagnostic host supplies a generation-bound logical page request
after closing the ordinary PC/menu to the field. RR's native first physical
box is 30 slots, not a 3,300-slot native array. To expose logical page110
the command swaps its reviewed physical window; the native PC still says
**Box1**, showing the actual native Ghost Rowlet in slot2. The user-facing
page selector, logical box labels, opaque escrow lock indicators, live UI
refresh while PC is open, arbitrary locations, broader species/profile
support, seven-world host and Android integration remain future work.
This developer/host command is not exposed to a player in the app.

The reviewed gate verifies exact cartridge SHA, idle keys, the two native
field callbacks, complete observed stable field LCD hash and known
PC-facing Viridian coordinates/group/map. The callback pair alone is
insufficient because ordinary PC dialogue uses the field callback. Open
or transition/menu states refuse. This exact LCD gate is conservative and
deliberately not a generic field-context detector; host must freeze native
execution and input throughout. It is safe to reject a valid field frame
that does not match the one reviewed witness.

Reuse R100's canonical logical store and stage, plus R77's complete native
alias/Flash preflight. Verify original donor, exact previously registered
world save hash, generation, full original EWRAM and party/PC aliases, and
new page contents. All changed RAM bytes must be within the native PC array;
all changed Flash bytes within its reviewed storage sectors and their
checksums. The native party and native save generation remain unchanged
during switching. Complete candidate Flash/EWRAM readback and unchanged
field boundary precede atomic canonical store publication. Pre-publication
failure rolls back native Flash and RAM with exact readback. If durable
publication is uncertain, stop instead of rolling back an already
published ledger. No crash-durable *paired* native Flash publication claim;
the resident coordinator still must provide this transaction discipline.
An unsaved native party/PC edit invalidates the old native aliases and
blocks page re-projection until it is reconciled.

## Actual native acceptance

Prior R77 two-owner exact fixture migrated to 120 logical boxes and Rowlet
logical slot3301 (box111 slot2), as in R100. One scoped RR core was mounted
from the previously normal-saved Viridian PC checkpoint. Four successful
commands:

| Logical page (zero-based) | Native occupied slot | Result in reopened actual PC |
|---:|---:|---|
| 0 | None | Empty |
| 110 | 1 | Ghost Rowlet, native Box1 slot2 |
| 0 | None | Empty again |
| 110 | 1 | Same Ghost Rowlet again |

Each successful operation changed 37 PC-only EWRAM bytes, full native
Flash and RAM matched expected post-write values. Native screen hashes are
recorded in the receipt. The two high-page screens were identical; both
empty screens were individually inspected. The native PC's real control
flow was used to close/reopen and withdraw, not a picture substitution.
Native party count settled from 1 to 2 when PC was closed. The unsaved edit
was refused by a stale native party/PC alias before any page write. The
normal real Save completed generation8, extended Flash settled, and
R100 reconciled final party0/party1, no duplicate or missing canonical
owners. The durable canonical checkpoint reopened exactly. This was one
core mount and zero resets; no additional cold native mount was used for
the final saved party in this R101 proof. R100 already separately tested
independent cold native page readback.

Open native storage and stale generation requests were refused with Flash
and complete EWRAM unchanged; injected pre-publication failure restored
both exactly. Additional focused safety tests cover callback-pair-only
false acceptance, wrong LCD/input/coordinates/cartridge, partial rollback
and stale request bindings (3 tests pass).

## Recovery and reproducibility

Cloud reset happened immediately after the successful native run. The exact
executed module and metadata receipt were reconstructed from the preserved
successful tool transcript; the reconstructed module was syntax checked
and focused pure tests passed. The reproducible native harness is the same
observed controller sequence refactored to use caller-provided private
archives and a temporary durable ledger; it was not rerun after reset.
No claimed new native outcome after reconstruction. The source-only
receipt records actual prior native execution values. No owner ROM, private
save, gameplay art or audio is in this checkpoint.

Reproduce with exact prior authorized R71/R73/R74/R76 archive files,
original Ghost/RR donors and the pinned scoped RR candidate in the private
receipt directory:
```
PYTHONPATH=tools python tools/xgba_paged_pc_live_rr_accept.py PRIVATE_RECEIPTS_DIR MGBA_LIBRETRO_CORE
PYTHONPATH=tools python -m unittest discover -s tests -p 'test_xgba_paged_pc_live_rr.py' -v
```
