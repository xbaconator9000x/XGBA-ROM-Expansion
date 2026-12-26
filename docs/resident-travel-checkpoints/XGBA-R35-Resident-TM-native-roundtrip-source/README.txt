R35 final actual native diagnostic: EXIT0, H&S -> FireRed -> H&S.
Both exact native game contexts prewarmed and retained in one modified
mGBA host; no boot/reset/title/Continue or core replacement in the trip.
A genuine H&S Route29 Cyndaquil seed was copied and diagnostically given
one TM616 via the existing canonical bag writer. This acquisition is not
claimed as native gameplay. The Cyndaquil record stayed identical. Seed SHA
58b0df4192419a4ff89e489261b8fe0bf6a9c08a7ade1f4b3a80df459dcadeb5.
Actual native FireRed TM Case displayed TM35 Flamethrower x1 and Cyndaquil
ABLE. Ordinary native inputs taught the move, removed TM35 and saved.
The native FireRed destination uses single-use TM rules; this particular
test does not introduce globally reusable TMs, and Johto's associated
entitlement is consumed to prevent duplication. Original Potion remains x1.
Native teaching also raised friendship 70->71; first return guard refused
that unreviewed change, then narrow receipt and replay verified exactly
that delta without broadening any other permission. Final complete repeat
applied 13 live RAM writes in H&S and native walk-out; two authenticated
requests. Exact H&S Flash differed by ten bytes at SB1 relative 0x258,
0x259,0x265,0x278,0x27e,0xaa0,0xaa1,0xaa2,0xff6,0xff7.
All 500 inactive party bytes exact, checksum-valid native sectors,
RTC preserved at commit, exact identity and source met-location63 restored
(FR foreign met197), same species155, PID/OT, XP149, IVs29/10/28/1/29/7,
EVs0/0/0/1/0/0, HP14/20, Tackle/Growl PP32/30 and new Flamethrower PP15.
FR save's native key rotated as normal Save behavior; H&S old/live key
preserved by narrow plan (no forced key change). Exact canonical
restore_fr_mon(original,actual) equals returned H&S record.
Final receipt json and native controller log included. Native UI screenshots
are kept private; no ROMs, saves, assets or binaries provided.
Build on actual XGBA-ROM-Expansion base a7f6eb73122869b6c4212d4fa2ce042868fd084a
plus cumulative R29 source; pinned mGBA fd9dc5c2cbf234365068855851107e762fc6211b.
Reproduce exact native ROMs using R29 and R32/R33 build receipts (ROM H&S
4eba64103cd7f700e800c6a972a12b7a2368daa76e09e8790d371124deb347e0;
FR e22554fa6c4b3bf968564f4cc0ef3dcfc07653e48c003865b3b779a1ebdb889d).
Copy tools/tests into base tree, compile tests/xgba_tardis_r35_party_tm.c
with CMake coordinator compile definitions/includes and native mgba static
lib. Run diagnostic with the exact private seed as described:
r35 HNS FR SEED fr-prewarm.controller.txt hns-party-departure.controller.txt fr-return.controller.txt BASE/tools/xgba_tardis_r35_bridge.py < fr-tm-native.controller.txt
No production pin changes or repo writes. This is not third-world,
seven-world, or Android proof.
