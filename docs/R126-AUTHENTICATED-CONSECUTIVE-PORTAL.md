# R126: consecutive paired native TARDIS transfer

## Root cause and fix
In the R125 native split-session proof, the second request was refused in
the same host. An exact no-write native diagnostic had source route 6,
destination route 3, source guard true, target guard false. Native scratch
was 0x000e0003 on the source and 0x000e0006 on the target. The dormant
world was valid but retained the route it selected on its previous departure,
rather than the cold-boarding coordinates. Reopening the host reset that
scratch, which explained the misleading split-session success.

The coordinator now holds a single ephemeral prior-departure receipt. Only
the successful paired native publication acknowledgement starts its pending
state; the actual last native source frame at the black midpoint freezes the
full EWRAM, IWRAM, Flash and LCD snapshot digest, source Flash digest, exact
scratch, route pair and host generation. The next return must match all of
these before any destination snapshot or staging is admitted. Native
previous-selected-route scratch can be admitted only under this receipt.
Ordinary cold boarding and legacy lane guards remain unchanged; no new
address, write mask, bag semantics or guest authority are introduced.

The Python resident host independently retains a non-serialized receipt
bound to the published canonical owner SHA/generation, dormant Flash,
selector fingerprint and preceding host generation. One acknowledged
ordinary active Save or PC page publication advances the owner receipt
exactly one generation, preserving the dormant world. A newly cold-mounted
host has no such receipt. The transaction still freezes both exact peer
images, stages the restricted destination projection, durably publishes
one owner, and resolves it, or refuses/rolls back and requires cold recovery.

## Verification

Independent C fixture tests compile the production guard and verify exact
route/host generation, frozen digest, Flash and scratch tamper refusal,
including rejection of selected scratch without a prior receipt. Python
fixture tests cover stale/malformed owner lineage, correct active Save
advancement, wrong route, both paired projections, same-host return,
rollback, replay and cold admission. 56 focused tests ran, 55 passed and
one optional test skipped, no failures:

```sh
PYTHONPATH=tools:tests python -m unittest test_xgba_resident_pc_portal \
  test_xgba_resident_pc_joint_guard test_xgba_resident_pc_compaction \
  test_xgba_resident_pc_bag_owner test_xgba_resident_pc_field_save test_regional_bag
```

Actual native mGBA host, exact private R125 owner
`f2b8d163bed33c86c12a2112a6d1036409c8ffdf101b83e1d0d2a77af057525a`,
was used without editing the owner, adding a synthetic party member, or
injecting native RAM. Native ordinary Saves (start menu), normal boarding,
menu selection, released-input request, black-midpoint transition and
automatic walk-out were driven via native controller frames.

| Host frame | Native event | Owner generation | Receipt |
|---:|---|---:|---|
| 1 | Cold mount at Ghost Grey | 10 | f2b8d163bed33c86c12a2112a6d1036409c8ffdf101b83e1d0d2a77af057525a |
| 804 | Ghost Grey ordinary Save | 11 | b20e7074c6a64442e55284ab7414db26ca29e8f5325cb81a6818e917f06160d0 |
| 2325 | Ghost Grey to Radical Red | 12 | 1a0c04af2a41a30776d447eb3cce60e9b5eff2b11ad97751d585a58ad98d460c |
| 4236 | Radical Red ordinary Save | 13 | 2fa5093b4e7bb252931cbf4a4b31528d926cfc80b7e87f28d682260a6485ef92 |
| 5179 | Radical Red to Ghost Grey | 14 | 2ce817d60716c24027d2fee9e409933061bac8e2521128ccccbe214a2dc6b5c2 |
| 5899 | Completed second native walk-out | 14 | same |

Both departures logged the frozen receipt and exactly matched prior
host generation. Both transitions activated the existing resident core at
the black midpoint with boot/reset/input injection=0. Second activation
was Ghost Grey **resumed**, generation 3 in the same host. Both Pokémon
canonical identities remained unchanged, depleted shared stacks stayed
empty, and Ghost-only ball ID 2 x2 plus key ID 68 x1 retained their regional
custody. Radical Red had no local or shared bag items. A separate independent
cold native open of exact gen14 displayed Ghost Grey and recovered the same
owner, party and bags with no additional publications. Private game and
owner data are not included in the repository.

Scope: this is a consecutive **paired** Ghost Grey/Radical Red native host
fix and cold proof. No seven-world owner, general item catalogue,
Android frontend, or user release is claimed.
