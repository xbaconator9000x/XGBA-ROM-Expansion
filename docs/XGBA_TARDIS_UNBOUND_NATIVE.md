# Unbound v2.1.1.1 native TARDIS endpoints

Restricted local patch for exact user-supplied ROM SHA256 `7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7`.
Uses exact local muted user-approved 32×48 artwork (not shipped). The two selected native sites:
- Shadow Base group 4 / map 10, zero-based (3,3), south approach (3,4).
- Frozen Heights group 3 / map 66, zero-based (25,11), south approach (25,12).

The native map header references and event arrays were parsed from the exact ROM. Both object positions and approach cells are collision/event-clear. Original event lists, map layout, story code, source art, and palettes other than a selected slot remain untouched. The installed ROM uses native event graphics table 0x8110e0, slot234 (bank0), palette tag121d, one native 64×64 frame with locally converted transparent artwork. Reviewed static map census found 635 map headers, 4426 object templates and zero base-slot234 references; this does **not** rule out every dynamic story script selecting it later. The native event template and its Home Johto Yes/No script are added to both sites using checked padding. No source ROM or sprite bytes are embedded in this source checkpoint.

The binary build (local inputs required) is:
`python tools/xgba_tardis_unbound_return.py donor.gba local-approved.png output.gba /path/to/arm-none-eabi-bin`
Result SHA256 `eb680915c0d6fb3ee886a564769bce0de4835ba473037c3c677d52144096b5e7`.

## Real native early-game arrival and return

Reproduce the genuine early intro with `tools/xgba_tardis_unbound_fresh_intro.py` (fresh New Game, no save state, 696 A input taps through the original intro, native D-pad walk to Shadow Base door, native Save Game menu). The original native witness is 128KiB Flash SHA256 `45adf5519135e889d9f5ca2b384714afbd6127a9ded033e23cb8cb2f1a244b01`; a separate repeat through the source witness generated a native Save at the same coordinates (3,4), group4/map10, with three local time metadata bytes different, SHA256 `70261ae655a7ccb09a0dbc7a28f67061c111e47d403277ab31b2ce0183aee3ff`. This is native first-arrival Flash, not a fabricated warp.

Compile `integration/mgba/xgba_tardis_unbound_probe.c` against the existing XGBA modified mGBA core and the first-trip helper, device and resource adapter. Provide the exact selected-position H&S ROM, copied accepted H&S Professor Save, local modified Unbound ROM, copied exact first-arrival Flash and output directory. The probe uses authenticated native H&S menu route4 (Dimension: Borrius), mounts Unbound only after guest request, cold Continue to Shadow Base, A on the actual native door and Yes for native route7; take-once checked, suspended H&S exact state/LCD unchanged, and H&S resumed in the same process. Both Flash files byte-identical after return. `PASS_NATIVE_UNBOUND_SHADOW_BASE_RETURN outbound=4 return=7 source_suspended_exact=1 both_flash_unchanged=1`. Add `--reproduced-intro` for the second exact native Flash above.

The unarmed stock libretro mGBA independently displayed the native refusal "Johto is not ready. Your adventure is safe." when choosing Yes, rather than falsely travelling.

## Frozen Heights diagnostic endpoint

Later location is installed and **natively proven only with a disposable diagnostic Continue warp**, not reached through normal story progression. Generate exact test copy with `tools/xgba_tardis_unbound_frozen_diagnostic.py` using the first exact native Flash. It changes only native Continue warp flag and destination (3:66,24,12), checks source section signatures and checksums, and regenerates the two checksums. No quest flags are edited. SHA256 `c45942d60ff62077894af3114351fe9e1c46f1d8178f3d0133c03e447bf9ab4f`. Never use on player's canonical save.

Run the same probe with this local test copy, option `--diagnostic-frozen`. The native Continue arrives at Frozen Heights; actual D-pad right and face north approaches the selected object, confirms Home Johto, authenticated route7 accepted and consumed exactly once, H&S resumes. `PASS_NATIVE_UNBOUND_FROZEN_DIAGNOSTIC_RETURN outbound=4 return=7 source_suspended_exact=1 both_flash_unchanged=1`. Both Flash unchanged. Native map/title and actual route menu are verified. This does not unlock Frozen Heights in ordinary gameplay or replace the intended story path.

Three focused Python tests passed with exact donor, locally supplied art, ARM tools, and private first-arrival Flash: exact binary patch hash, original events unchanged, selected coordinates correct, wrong-donor/modified code refusal; diagnostic warp allowed-byte isolation. This witness is two-site native Home Johto travel only; no arbitrary shared party/items, direct all-world Unbound menu, whole story completion, Android or public release. Do not distribute patched ROM, original ROM, artwork, or private Flash.
