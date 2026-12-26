# R75: native Radical Red reusable TM35 and learned move custody

This is an isolated opt-in checkpoint adapter for exactly reviewed
Radical Red 4.1. It does not alter the common host or existing R73 profile:
the current resident RAM allowlist deliberately does not write the machine
pocket. No arbitrary TM sharing or native cross-game move execution is
enabled. No game assets, original ROMs or save data in the source commit.

## Exact native fixture and teaching

Original owner-supplied Radical Red donor SHA
`679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f`.
The item registry at 0x13c0000 and actual native item323 row hash, TM Case364
row hash, native move53 full-name and 12-byte battle record hashes are
independently pinned. Importantly, the obsolete stock TM table at 0x45a5a4
has no native references in this donor; its equal-number entries do not
establish the expanded runtime mapping. All other machines remain unreviewed.

The exact previous actual R73 normal Save generation5 SHA
`b2dc9c57fa92251e1f585c51ccbc6930ad19abecac5ea6b82b84bdbb8083ab81`
had empty native key and machine pockets; the explicitly diagnostic
item-only fixture added native TM Case364 ×1 and TM323 ×1 to their correct
extended pocket slots, without changing the party/story/other pockets or
ordinary Flash checksum. Staged SHA
`6dd5d938e97eb6244070ee3db42ba7d45a522af1b6d14d98021adc045fb183f0`.
This is **not** a native TM acquisition claim.

Actual native gameplay was then independently executed on the original
unmodified RR and exact H&S-avatar resident candidate SHA
`26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140`.
Ordinary START > Bag > Key Items > TM Case > Use, native machine menu
displayed **No035 Flamethrower**, Fire type, power90, accuracy100, PP15.
Native party selection identified the existing Lv6 Cyndaquil as compatible.
Actual ordinary selection taught Flamethrower; native menu still displayed
the TM after it was used. The ordinary START > Save completed (wait for
Flash programming, do not treat partial bank as valid). Both new normal
Saves advanced from generation5 to generation6:

- original RR `7188e966445c6b263c9b6efc6b3ce221fd35f5b29dad5301afd6f8704d4c8c72`
- resident RR `c59b13d625ad8f19c7457be6d6470ba2c489ce69bf7feacaa353f191b44ae98b`

Native authenticated readback found exactly the same Cyndaquil identity and
native party order. New move ID53, third slot, PP15; friendship increased
by one. Exactly three native 100-byte Cyndaquil record bytes differ
(offsets41/48/54); Rowlet plus all four vacant party records identical.
All five native pocket arrays and previous active bank exact unchanged:
TM323 ×1 and TM Case364 ×1 persist. Thus the machine is **reusable**, unlike
stock FireRed's single-use TM35. Fresh resident cold Continue independently
showed No035 Flamethrower still in the native TM Case, and Cyndaquil's
native Summary listed Tackle35/35, Leer30/30, Flamethrower15/15. The actual
native 600-byte party mirror and machine row read exactly the saved data;
Flash unchanged while inspecting. Native screenshots inspected individually.

## Origin-keyed semantic custody

- Native item identity `radical-red.4.1.item.0143` (323).
- Native learned move identity `radical-red.4.1.move.0035` (53).
- Shared canonical entitlement `tm:FLAMETHROWER`, **reusable**, count1.
- Other RR machines and the native TM Case remain region-local, at exact
  existing native positions. A raw machine number never authorises mapping
  to a different move or policy. The same-number FireRed machine is
  single-use; the reusable RR entitlement stays escrow. Ghost has no
  reviewed reusable counterpart, so it remains escrow there too.
- Return to RR can stage the reviewed shared TM only if its native TM Case
  already belongs to the authenticated checkpoint. No case is generated.
  Overstack, occupied unrelated row, local custody mismatch, hidden holes,
  stale full Flash/generation and unsupported donor refuse.
- Ordinary R73 ball/Potion projection composes with this opt-in machine
  projection without altering other regional pockets or the party record.
  Existing pair party translator correctly refuses the newly learned
  unreviewed cross-native move; this prevents silent loss/unverified move
  execution. The exact learned card can be retained on RR while projecting
  bag entitlements, but live deployment across worlds awaits a separately
  verified destination move binding.

Tests use exact native fixtures `XGBA_RADICAL_RED_DONOR`,
`XGBA_RR_TM_BASELINE`, `XGBA_RR_TM_STAGED`,
`XGBA_RR_TM_NATIVE_AFTER`, `XGBA_RR_TM_ORIGINAL_AFTER`,
`XGBA_RR_TM_COLD_RAM`. The two native controller scripts use the pinned
private mGBA diagnostic, fresh private directories, actual button inputs and
ordinary Save; no RAM edits or forced story events in teaching. Five focused
tests cover exact item-only staging, local/escrow policy, guarded TM removal
and re-projection, both actual native teaching saves and cold readback.

28 regression passes across new and existing bag/ledger tests; one optional source-profile regeneration skip.
