R31: exact Heart & Soul native New Bark checkpoint and FireRed guest request
Source-only diagnostics; the coordinator and all production pins are unchanged.

Build against XGBA a7f6eb73122869b6c4212d4fa2ce042868fd084a plus R29 cumulative
source patch (tree 139bd6e9a31a1d0c1f85aea3ffc6611adadb186e). Follow R29 to
recover the reviewed walk ROM: 4eba64103cd7f700e800c6a972a12b7a2368daa76e09e8790d371124deb347e0.
Build pinned mGBA fd9dc5c2cbf234365068855851107e762fc6211b after applying
integration/mgba/apply_core_patch.py, then build xgba-tardis-coordinator.
Build the standalone tests/xgba_tardis_hns_r31_native_probe.c using its
identical flags, include paths, and static upstream-mgba/libmgba.a plus -lm.

Use the independently authored native test Flash ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83, originally saved in native New Bark.
With a private local directory and nonexistent private output, run:
XGBA_R31_PRIVATE_FLASH=/PRIVATE/checkpoint.sav ./probe /PRIVATE/hns-walk.gba /PRIVATE/base-test.sav new-bark-to-firered.controller.txt
Then in a fresh process, read-only against the native output:
XGBA_R31_INSPECT=1 ./probe /PRIVATE/hns-walk.gba /PRIVATE/checkpoint.sav cold-new-bark.controller.txt

Observe ordinary native Continue → D introduction → native menu Save → New Bark
(23,12), D vars 1/2 → one authenticated guest request to target 1 (FireRed),
request routing generation 1 and exact reviewed source hash. This was a resumed
test input, not a new game or the real campaign. No boot UI is intended during
actual future travel: the separate cold test merely checks ability to restore
New Bark at startup as a prerequisite for a resident prewarm.
The input Flash hash remained unchanged; exact generated Flash restored in a
second process with New Bark rendering. Native digest can differ between runs;
the recorded output is a witness, not the old historical walk save pin.
FireRed was not mounted, no transition or inventory transfer was attempted,
and production --shared-resident integration remains unverified for this pair.
No ROM, Flash/save, game art, or audio is included.
