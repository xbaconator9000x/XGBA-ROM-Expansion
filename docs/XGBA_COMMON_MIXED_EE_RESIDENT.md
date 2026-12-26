# R77: reviewed five-context resident pilot

This opt-in host extends the exact four-context mixed campaign with native Emerald Expansion (Littleroot). It does not replace existing normal modes.

Actual uninterrupted headless native controller route: Ghost Grey → Radical Red → FireRed → Heart & Soul (New Bark Town) → Emerald Expansion (Littleroot) → Radical Red (Pallet). All five native requests completed the existing warp and walk-out. Each context is prewarmed before user control, with exact cartridge/Flash, native callbacks, story location and OAM gates; no boot, reset, injected input, or live RAM writes at commit. Gold is used in all five contexts. This is a bounded native continuation from existing private campaign checkpoints, not a complete campaign from New Game.

The exact reviewed compatible RR Cyndaquil card enters Hoenn with its identity, nickname, OT, XP, IVs, EVs, ability, moves, held item, level and HP; native storage location representation is translated. Native party displayed level 6 and 22/22 HP. Ghost Rowlet stays in explicit canonical custody when its exact native species/ability binding is unreviewed. RR receives both cards unchanged on return. Ordinary Hoenn Save increments its active Flash generation from 1 to 2, exact party record preserved. Returned RR Flash is byte-identical to its earlier normal save. Unreviewed native party progress fails closed; regional inventories and PC sharing are not generalized by this pilot. It neither makes every species available nor claims Unbound/Odyssey integration.

The private replay requires exact authorized ROM and Flash inputs; none are distributed here. Existing source-build and art tooling produces the reviewed Emerald Expansion native cartridge and H&S avatar; private input hashes and layout gates are in code. Reproduction uses the same exact four-world prior seeds, one normal empty-party Littleroot seed, native source-built Hoenn image and `tests/xgba_tardis_mixed_ee_controller.txt`. Launch the headless coordinator as:

```
xgba-tardis-coordinator --shared-mixed-ee-resident PRIVATE-MANIFEST ghost-grey tools/xgba_tardis_shared_transition.py PRIVATE-GHOST-SEED PRIVATE-FR-SEED PRIVATE-HNS-SEED PRIVATE-EE-SEED < tests/xgba_tardis_mixed_ee_controller.txt
```

The C transaction routine verifies dormant Flash/context and commits the stored projection only after the private shared ledger validates it. This scoped route accepts H&S↔Hoenn and RR↔Hoenn; arbitrary FR↔Hoenn direct selection is not enabled in this mixed mode (the independent earlier common five-world route remains unchanged).
