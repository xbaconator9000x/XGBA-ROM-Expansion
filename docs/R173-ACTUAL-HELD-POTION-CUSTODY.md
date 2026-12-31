# R173: actual native held Potion custody over the resident phonebox

The sealed Gen79 authority (`ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f`) was not altered. This is an isolated exact successor clone and limited H&S → Radical Red witness, not a new production release or broad held-effect adapter. All three native cartridges are the exact R172 mounted versions, with the pinned patched mGBA resident host (`fd9dc5c2cbf234365068855851107e762fc6211b`, existing core patch, static parallel-2 build).

## Native source and one held entitlement

The original H&S bag already contains one Potion previously obtained from the native R160 Mart purchase and remaining after R161 native use. On the actual native Cherrygrove PC field I opened Bag → Medicine → Potion ×1 → Give → Spiritle, and the native screen said it was given a Potion to hold. RAM changed the same Spiritle's held item from 0 to native H&S ID28 while Flash remained unchanged. Later ordinary field walk from Cherrygrove through Route29 (four actual wild encounters fled, no battle damage) and New Bark reached the native phonebox at (23,14) through normal input. The first Save advanced H&S bank26→27 and debited only that Potion, leaving nine balls, H&S key items461/874 and regional cash2600. Only observed walking friendship deltas (Quilava70→71, Chikorita78→80 and Spiritle73→74) and held custody changed; storage unchanged. A partial new bank was refused. Independent native Continue retained the held item and exact active party/PC.

- Gen80 clone `76f2293622f73894de23359ac024a41ee24329ee2fddb07a60824d6812d44672`.
- H&S Flash `bdf7ebd98a22cd90163b324b66f19281db527a6b141b819ca6c25cac78cb2a06`.
- Original H&S item28 and RR item13 exact reviewed Potion records have no automatic held battle effect. The held entitlement is sealed separately from the raw Ghost-origin creature record, preserving its native provenance. While held, only the explicit H&S→RR route is admitted. The raw Ghost origin view cannot be used to travel there; no held effect is assumed from numerical IDs or matching names.

The first host was stopped by its correct fail-closed request guard when the controller polled before selecting the native Yes prompt. No pending request, transfer, or owner mutation was accepted. A second resident process resumed from the exact completed Gen80 native H&S Save, not from edited RAM, and waited for the actual confirmation. This means source acquisition was saved and legitimately cold-resumed before travel; the **transfer itself** was uninterrupted in one resident process.

## Actual same-session destination

In a resident host with all three exact contexts, RR native target cold boarding was observed, Ghost remained dormant. Real H&S phonebox menu selected Dimension Kanto/RR and confirmed Yes. The native request was consumed once, frozen peers and OAM were verified. The source held entitlement projected to RR native held ID13 on the same Spiritle active card, without a shared bag Potion. Independent actual RR cold boot of the exact projected target proved held13, HP19, PP31, active party3 and Rowlet boxed. C native combined stage guard and exact byte readback passed; owner publication occurred only after native stage. The black midpoint resident transfer activated the existing RR context (`boot/reset/input injection=0`), then native walkout; H&S departure and dormant Ghost snapshots remained byte-identical. No arbitrary position or progression write was used.

- Gen81 clone `97a1914bb3c8890100646b74edc21c9fb954978ad792a6507c227ea68c60586d`.
- RR arrival Flash `24d2e19c5a9ad7a9287ebc4742f7faa7fe11442843d8d6893526573417d987e4`.
- Actual RR arrival native held13 and zero bag Potions; shared nine balls. RR regional cash3000, Ghost unchanged. Native player and creature OT/PID, current HP19/19 and Startle PP31/35 preserved; Rowlet slot1 still boxed.

## Native Take and durable closure

In the same active resident RR context: Pokémon → Spiritle → Item → Take. The native game said “Received the Potion from Spiritle.” Actual RAM changed only RR item byte34 from13 to0; native bag displayed Potion ×1, while Flash remained the arrival bank. Native ordinary Save overwrite confirmation completed, bank21→22. Partial corrupt banks refused. The final active native party, full storage and nine balls matched exactly; the sole card change was held13→0, the bag now had Potion ×1, cash3000, no PC loss. Independent cold Continue and a real Bag screen displayed Potion ×1. Source H&S remains a stale frozen mirror (still physically held in its earlier save), which is **not** an extra canonical owner. Active shared inventory is one Potion and the separate held receipt is closed `returned-to-bag`. No further route admission is enabled by this narrow diagnostic.

- Gen82 clone `a3487099aa0b44d9aa0a15c9f7aed4ad326cf857c16d2e0fbc1568e401561c82`.
- Final RR Flash `acd5cb1673ed4b7efc7a7944987a891a7aeeb27d7b6bdacdc7ff0b7c3784a87a`.
- Actual independent cold snapshot `bffdbab4a382e7a570277569e983b55d29017387b1cb6a205f63c5d9b35985a0`.
- Native Save acknowledgement advanced the active host lineage to82. A deliberately corrupted cold receipt and injected atomic file replacement failure left the clone unchanged; the ordinary complete receipt then committed. Stale re-use refuses.

The source-only harnesses `tests/xgba_primary_held_potion_source_host.c` and `tests/xgba_primary_held_potion_native_host.c` use the same R172 patched static mGBA build and the compiler flags/link library recorded in its CMake target `xgba-tardis-coordinator`. The exact native source/target guards and optional historic-receipt regression are in `tools/xgba_primary_held_potion.py` and `tests/test_xgba_primary_held_potion.py`. Existing authorized source archive fixture layout is recovered with the R172 registry helper; current private receipts are supplied through `XGBA_R173_ROOT`. No ROM, audio, save or owner archive is included in GitHub. The private clone proof is separate.

This proves **cross-world held custody and native Give/Take** for one already-reviewed common medicine. It does not prove an automatic battle held effect (Oran Berry, Lucky Egg, Leftovers) or acquired-TM reuse rules across worlds. Those remain future native tests, rather than automatically mapped by this result.
