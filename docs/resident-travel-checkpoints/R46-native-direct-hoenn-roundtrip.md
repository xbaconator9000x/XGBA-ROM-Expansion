# R46: actual joined resident Johto → Hoenn → Johto with native mutation

New integrated native proof, rather than repeating isolated transfer tests. Exact native H&S walk 4eba64103cd7f700e800c6a972a12b7a2368daa76e09e8790d371124deb347e0 and EE R39 28df2e04f464104eb08801c6f96738916a3577b7872140c96bafdefef3786afc, original H&S test seed bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1. Actual mGBA source and R40/R43 coordinator/guards. Mount both cores before travel; native save at first Hoenn phonebox, normal H&S continue and first departure from test seed, inward boarding and authentic target2/gen1. Same-mounted native EE projection, 197 changed live bytes. Native menu Potion use, ordinary Save gen2, authentic guest target7/gen2. Actual same-mounted H&S return projection 86 live bytes, native automatic walk-out, exact both original core pointers and dormant Flash. No reboot/title/Continue during either trip. Native proof EXIT0:

```
PASS authenticated native request target=2 generation=1
Committed exact native projection: 197 live bytes
PASS authenticated native request target=7 generation=2
Committed exact native projection: 86 live bytes
PASS direct Johto-Hoenn-Johto same-mounted route, native Save witnesses and canonical transactions.
```

Independent actual native Flash receipts via `tools/xgba_tardis_r46_resident_receipt.py`: both actual destination snapshots byte-for-byte match separately staged canonical results. Party had one Cyndaquil on departure and return. H&S and EE native Pokémon record differs before/after local battle item use/returned projection at **only** byte30 (hpLost 6→0) and byte86 (current HP 14→20). Potion×1→0, all PC records unchanged. H&S gen6; EE gen1 arrival / gen2 native Save; H&S native returned projection gen6 (no artificial Save generation increment). Example native final H&S SHA d4b82cc326a8645aaf285e6841f6e9647bcc27485def5e8c8be24070f13fc140. Native inputs and receipts local only.

Reproduce using CMake target `xgba-tardis-r46-two-resident` with exact local H&S ROM, EE ROM, exact native H&S seed, R46-ee-prewarm.controller.txt, R46-hns-out.controller.txt, R46-ee-heal-return.controller.txt, local canonical bridge path and a newly created private receipt directory. Then run independent verifier on receipt directory. Exact old isolated tests remain checked off; this integrated direct pair is the evidence, not a full three/seven-world run. H&S and EE exact private builds, source/art inputs, and native test receipts persisted locally with verified SHA manifest. FR R36 exact candidate recovery and third mounted route, Ghost/RR inputs, full itinerary, D updated scene, dex/avatar, and modified Android remain outstanding. No ROMs/saves/audio/third-party art included in repository.
