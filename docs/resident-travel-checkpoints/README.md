# Resident TARDIS development checkpoint — 26 December 2026

This source-only recovery branch starts at a7f6eb73122869b6c4212d4fa2ce042868fd084a; the R29 cumulative patch exactly reproduced tree 139bd6e9a31a1d0c1f85aea3ffc6611adadb186e. It includes the earlier five-world coordinator, PC, bag, Dex and story-gate work. The R31–R36 experiment adapters and runners are under tests/ and tools/; each experiment's original receipts, controllers and recipe are kept in its own directory below. These are diagnostics, not relaxed production profiles. See docs/TARDIS_SHARED_FIVE_WORLD_NATIVE.md for earlier native integrated replay limitations.

R33 proved an actual two-resident-core Johto–Kanto–Johto return with empty and nonempty party, followed by R34 actual Potion use and R35 actual TM teaching/consumption. R36 proved a direct Kanto→Hoenn request, but did not mount Hoenn. R37/R38 reproduced an independent EE candidate and progressed genuine native intro to outdoors; no save or third-world arrival completed before an environment reset. Do not confuse previous five-world authored fixtures with the newly rebuilt resident path; no all-seven, Android, or public release claim.

R38 recovery: use a fresh local EE source checkout 79dd436920845ebc145577649de624f65298c209 and original user-provided TARDIS art 396272.png (SHA256 2c3ea17fbbd75859607cd7395665d52ccbc8797a1a41afb725b18a2d9a9e07f1); execute tools/xgba_tardis_emerald_source.py <ee-dir> --sprite <art> and tools/xgba_tardis_direct_source.py <ee-dir> 2. R38-ee-source.patch is a text-only record of modifications, not a standalone replacement for these installers, which also generate local art files. Build with the pinned native ARM toolchain/wrappers and SOURCE_DATE_EPOCH=1798291096 TZ=UTC. Exact observed ROM SHA256 28df2e04f464104eb08801c6f96738916a3577b7872140c96bafdefef3786afc, ELF 96aa901726c1a1cc1a97d51e4c5b9949798c5e7d89cf185d1e171c196b94936a. No ROMs, saves, art, audio or compiler outputs are included.

Next: replay the real opening, normal Save, authenticate Hoenn native request and verify guest ABI; mount third context before travel and perform Johto→Kanto→Hoenn→Johto with Pokémon, PC, bag and TM mutations. Keep unsupported IDs in escrow and story/region mechanics local, verify both native contexts and hashes at each step. No substitution, silent clamping or forced Johto hub.

R39: exact native opening and ordinary generation-1 Save at (5,9), then native phonebox dialogue; see R39-native-hoenn-save.md and controller. R40: source-only integrated three-core draft and stricter candidate reconciliation; next acceptance requires first native Save at (2,17), compilation, and end-to-end replay. See R40-three-resident-draft.md. Cloud read-only prevented native build; no third-world transfer claim.

26 Dec latest author-approved dialogue: use D-dialogue-2026-12-26.json/.txt (the last of Wade's five sequential exports, 18 sections, 102 lines, 13 scrolls). tools/xgba_tardis_dialogue.mjs and tools/xgba_tardis_apply_dialogue.mjs provide an opt-in exact anchor-checked source revision after the known object/menu installers; use --check first, then compile a separately reviewed native candidate. Existing exact native ROM recipes/pins remain untouched. The dialogue export and pure source transformation passed 19 JS assertions; native character rendering, screen fit and live playback are not yet verified.

R41: [hosted source gate](R41-hosted-source-gate.md) runs a branch-only source suite and public-mGBA compile/link with ROM-free Hoenn/Johto live-plan mock guards. Native gameplay still needs exact local user inputs; no private assets are transferred.

R41 hosted run 51927390821 passed both jobs: actual pinned mGBA linked both diagnostic executables; synthetic Hoenn/Johto apply/rollback guards passed; 152/169 Python tests passed (17 private-fixture skips), Node dialogue test passed. R42 strengthens full native Flash bank/checksum validation with additional mock guards. See R42-native-bank-guard.md. Actual multiworld gameplay remains pending.

R43 adds [transaction and ordinary Save witness guards](R43-transaction-guard.md): independent precheck/readback, both rollback attempts, checksummed candidate publication and post-rename fail-stop. Branch-only hosted test compiles actual diagnostic and runs ROM-free injected failures. R42 hosted both jobs passed (run 51927841096); R43 results pending until hosted verification.

R44: [native Hoenn first arrival and authenticated request](R44-native-hoenn-south-save.md) passed actual native replay at (2,17), including live unchanged ABI mirror checks and exact Save-bound request. Real third-resident projection still pending.

R45: [live Hoenn first arrival and native Potion consumption](R45-hoenn-first-live-potion.md) passed: 197 native RAM changes, imported Cyndaquil 14→20 HP, Potion consumed and native Save gen2; independent canonical return matches without mounting H&S. Full resident itinerary still pending.

R46: [native joined Johto–Hoenn–Johto round trip](R46-native-direct-hoenn-roundtrip.md) PASS: both original resident cores preserved, two authenticated native requests, actual native Potion use/Save and same-mounted walk-out/return; exact independent receipt with all PC records unchanged. Continue next new integrated world rather than repeat this route.

R47: [native three resident direct Johto–Hoenn–Unbound–Johto](R47-native-three-resident-unbound.md) EXIT0; actual third arrival, native ordinary saves, 3 authenticated requests, distinct UB bag and party format, preescape story gate unchanged, all three exact independently verified projections. Next add worlds rather than repeat isolated checks.

R48: [production resident transaction](R48-production-transaction.md) unifies the actual interactive CLI with the native replay transaction, 10 new real-file/mock-core cases pass. No repeated gameplay claim.

R49: [Odyssey live PC planner](R49-odyssey-coordinator-live-pc.md) extends the actual exact-natural guest adapter to all compatible native PC slots and full bank validation; compiled and new synthetic tests pass. Native joined fourth-world proof remains next.

R50: [four resident direct route](R50-native-four-resident-odyssey.md) actual Johto→Hoenn→Borrius→Talrega→Johto, four authenticated native requests, exact same cores, ordinary Saves, actual natural Talrega arrival and local-pair preservation, independent byte-exact receipts. Native proof and private durable save backups completed. The full seven-game itinerary remains outstanding.

R81: [native revised D intro and resident Pallet first leg](../XGBA_JOHTO_OPENING_RESIDENT.md), separate from the older seven-world route.
