# Native direct Ghost Grey / Radical Red travel

These source-only deltas target the exact previously accepted native phonebox
return fixtures. They show all six other campaign names, plus Cancel, on both
cartridges. The current campaign is excluded. The existing game-specific native
multichoice table is copied byte-for-byte (69 records in Ghost Grey, 65 in
Radical Red) and one new row is appended. The stock RR native RAM-backed records
32 through 37 are retained as RAM references, not misclassified as ROM pointers.
No donor maps, existing native items, party records, scripts, or saves are
bundled. No existing object graphics table is modified by this delta.

Build with the existing direct-script source and private fixture ROMs:

```
python3 tools/xgba_tardis_binary_guest_direct.py ghost-grey GG-RETURN.gba GG-DIRECT.gba ARM-BIN
python3 tools/xgba_tardis_binary_guest_direct.py radical-red RR-RETURN.gba RR-DIRECT.gba ARM-BIN
```

The generated Thumb route handler checks the XGBA magic, protocol version and
specific route readiness before committing. It never commits the current
campaign or an out-of-range route. The chosen campaign and result occupy the
native temporary script variables only. Cancelling does not submit a request.
A campaign can appear in the menu while safely refusing if not mounted and ready.

## Acceptance fixture

Use the same exact patched mGBA core and provider as the prior local route
checks. The standalone CMake project under integration/mgba/ghost-radical-direct-probe accepts the patched mGBA and XGBA checkout paths.
Run the probe against the two exact direct ROMs and their own copied fictional
native Flash. In this fixture Ghost Grey cold-Continues in Pallet at (25,14)
and Radical Red cold-Continues in Pallet at (20,14), in front of their
selected boxes. These are the prior native test saves, not user saves. The
separately documented Ghost Grey diagnostic staging warp is absent from the
actual direct-travel cartridge.

The probe checks the native Pallet layout and positions, unarmed Hoenn
refusal, authenticated single-consumption routes 6 then 3, native movement
on the destination, and correct resumption of the suspended source. It checks
that both Flash copies remain byte-for-byte exact. It mounts only these two
campaigns, never Heart & Soul. No other guest-to-guest route, shared story
or party transfer, or launcher integration is claimed. The RR phonebox keeps
its previous exact static-fixture graphics assignment; its dynamic-script
compatibility across a whole release is not established by this direct proof.

Three focused Python checks cover exact generated deltas and row preservation,
campaign choices, and refusal for unmatched inputs. The exact-output test
requires private input paths supplied through GHOST_FIXTURE, RR_FIXTURE and
ARM_BIN. The outputs here contain source only.
