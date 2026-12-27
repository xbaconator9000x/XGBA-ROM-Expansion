# R95: actual same-player resident held-item transfer with origin-specific effects

Private exact-owner proof; source-only, no ROM/Flash/audio distributed. Base
5370a0f6d8f4db6accbe1b407f2015dbd1d28eba, tree
0f2fc3c6cc351e9ca74dc164def3744a54cbf918. Existing R89/R92 and R94 independent
profiles remain unchanged.

## Reviewed composition

R94 proved actual native RR Lucky Egg XP factor 2.5, and private foreign
Kinder Egg alias375 factor 2.0. R95 composes the exact native R94 held
candidate f57d85af98c180fd61e261ce70c13bc1db334a6261ff71eee1d25eb0c3a35890
with the exact R89 scoped RR resident candidate
dbc70098167bf7eff8ee8d784fafa49a8a43ecca42c5691bedace4cca1d2a2cd.
All 569 differing source bytes are disjoint from the resident changes;
the exact combined SHA is
d41dbaa48be498019eee1911aaafed804fbd31fd0694a5aae26e87dd64311f94.
Unchanged existing resident GG cartridge
3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4.
Original owner-authorized donors and base party/save recipes in R92.

The test-only initial fixture equips **one Ghost Kinder Egg** native slot197
to the naturally acquired R92 Ghost Rowlet. Original ordinary source
fdd618ec5c238f10cc3be1773918f4262e7597e11cef0ca8faf0eb79a17c894f,
fixture 74391b546c96dd71f5f6598cc0a6363c670bbcd6b9407501a52d4d7b44cf18f6.
Only physical Flash bytes 12372, 12373 (native record checksum), 12402
(encrypted held field) and 16375 (native section checksum) differ.
No actual item acquisition claimed; moves, experience, healthy stats,
true original owner, native bags, local story progression are unchanged.
RR is the R92 exact fresh same-player empty native seed
48666a83a12759d72e2b4b19035682169ce09935fd6f2d1c24a99d1913ad4ead;
native menu gating remains until its starter event. No arbitrary flags.

Explicit host mode:

    --shared-pair-held-resident manifest.tsv ghost-grey tools/xgba_tardis_joint_held.py RECEIPTS OWNER_GG.gba OWNER_RR.gba

Receipts must have exact `johto.sav`, `ghost-origin.sav` and
`ghost-held-origin.sav`; manifest exact guarded GG/combined RR builds and
fixture/empty save. Use `combine_rom(rr,ghost,resident)` and
`held_fixture(ghost,raw)` pure private materializers. All old modes reject
the combined held-effect pin; shared held planner must use it explicitly.

The envelope `xgba-joint-held-origin-v1` seals the authenticated complete
Ghost-origin item receipt (identity ghost-grey.1.0.5.item.00c5, acquired
policy unknown as a held-only item), full source-specific effect factor,
mon UID, exact candidate SHA, mapping GG197 / RR375, and the embedded
existing trainer-bound V2 joint ledger. Native slot197 in RR is never
treated as an alias. Validate exact origin receipt against every canonical
and projected record revision; fail closed missing/changed receipt,
unexpected held slot, unsupported item replacement/consumption/acquisition,
or unsupported boxed encoding.

## Actual native forward route

Native source summary inspected: Rowlet Lv6, Grass/Ghost, OT AAAAAAA,
visible ID49250, item **Kinder Egg**. Its full preserved PID/OT are
0x89614d84 / 0x661ec062. Native actual TARDIS requests Dimension: Kanto.
Generation2 joint commit, source live writes0, target104, whole peer
Flash/EWRAM/RTC verified, no boot/reset/input injection. Source suspended
Flash remains exact fixture above. RR native arrival Flash
0cfb89b0ac5b9e0d07162469f2a2d0e67772c747d0d23bce5d5d817c892677b8.
Actual native card readback: same trainer, original same-owner Rowlet,
approved RR alias375 (not native Lucky Egg197), 10 Poké Balls, empty PC.
Arrival native LCD Gold/phonebox correctly rendered. No new battle reward
test here (R94 tested actual reward separately on exact held candidate).
Headless silent; no audio captured.

## Same-process return, ordinary Save, independent cold Continue

After native automatic walk-out in Pallet Town, RR's own ordinary Save
and overwrite prompts produced generation2
2ebcc768cd3e6d2f43a40fd704d840b353b7a0f7bc1be4321ab4d919f3d75530.
Stable +240 frames; independent native cold Continue confirmed identical
Flash, field callbacks 08056535/080565b5, Pallet (20,14), identity, native
approved Rowlet alias375, and exactly 10 Poké Balls. RR still hides its
Pokémon menu before starter event; no story flag hack.

In the still-running original resident coordinator, checkpoint witnesses
the normal RR Flash. Actual TARDIS menu selects Future: Kanto. Joint
generation3 commits RR -> GG with source/destination live writes 0 because
the exact existing source-specific records already match; both whole peer
Flash/EWRAM/RTC verified, no boot/reset/input injection at commit or
black midpoint, native automatic walk-out. Ghost return Flash exactly
74391b546c96dd71f5f6598cc0a6363c670bbcd6b9407501a52d4d7b44cf18f6.
The origin-sealed ledger identifies the original Ghost item as native197,
never RR's native Lucky197. Both worlds preserve the same full original
OT/player, one own Rowlet, no boxes, and all 10 Poké Balls. Native GG
post-return summary visibly says **Kinder Egg** and matches the original
native summary LCD byte-for-byte SHA256
4caeba546653646f9be02dd71feded4513b2ce698ab31a2df55695b8910b050d.

Native normal GG Save generation3
299da19b28dae71fd9d013d85501d2daa5d676412d9bba62a0aabaa197edaa7f,
identical +240 frames. RR suspended native Flash remains exact normal
RR Save. Independent cold native GG Continue at Pallet (25,14), field
callbacks 08056535/080565b5, party count1, exact unchanged normal Flash;
actual native held summary reopened and matched the same exact LCD hash.
These independent cold checks do not interrupt the earlier resident trip.

Scope: real resident roundtrip and native Save/cold on both sides, not a
generic arbitrary held effect, acquisition, bag removal/equip, active RR
battle with the combined cartridge, or a claim that seven worlds are done.
R94 separate native battle verifies the composed exact hook semantics.
An earlier log formatting exception correctly left both Flash files
unchanged and sealed the route; corrected before the successful native
roundtrip. The two successful trips occurred in one process.
