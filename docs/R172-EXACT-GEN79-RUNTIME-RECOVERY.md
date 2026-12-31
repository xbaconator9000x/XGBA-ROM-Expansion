# R172: recover the exact resident Gen79 cartridges

Previous R163 authoritative generation remains unchanged. This checkpoint addresses the missing local runtime after the working computer reset. It is not a new cross-world transfer and does not change gameplay, item or registry admission rules.

Three exact original owner inputs and the existing private H&S dictionary delta and approved art are sufficient. No ROM, delta, private archive reference, audio, or save is included here. The recovery tool verifies each input against the existing reviewed SHA256, uses the existing source-only mount functions, and refuses any resulting mismatch. All output is local to a new private directory. GNU ARM binutils 2.44 and the already reviewed exact Smol decoder were used. No alternate input may silently substitute.

```
python tools/xgba_recover_gen79_runtime.py HNS.gba Ghost.gba RR.gba \
  HNS-private-delta.zst approved-orange.png ARM-bin-directory Smol-decoder \
  new-private-output --owner owner79.json.gz --core exact-mgba-libretro.so
```

The arguments are files or directories already available to the owner; the tool has no network capability. The optional last two arguments require the exact authority and the independently reviewed native mGBA core. Native audio output is discarded by the existing session wrapper. It boots each distinct cartridge with its own exact owner Flash clone, follows native Continue, verifies actual RAM party count, active party bytes, full PC storage and unchanged Flash, then records private screenshots and save clones. It never updates the source authority or executes a resident handoff. No claim is made that this stock core replaces the patched resident coordinator.

| World | Mounted SHA256 | Native cold bank | Party count | Boxed slots |
|---|---|---:|---:|---|
| H&S | `85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f` | 26 | 3 | 1 |
| Ghost Grey | `0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677` | 9 | 3 | 1 |
| Radical Red | `05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232` | 21 | 2 | 0, 1 |

Gen79 raw authority SHA256 `ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f`. This exact owner remains untouched and active in H&S. Each world's cache Flash SHA is checked against the sealed owner record. Cold snapshots are independent, so dormant RR's old projection is validated against its own cache rather than mistaken for an additional canonical owner.

Next work is recovery of the exact historical registry bindings and patched coordinator, followed by a genuinely new observed resident item/held-effect transfer on a disposable clone. Origin-only native item tests from previous milestones do not demonstrate that portability.

## Exact historical registry recovered as well

The existing R128–155 fixture helper and every strict R156–163 binding constructor were rerun using the historical archived native receipts. This reconstructs the full binding registry without relaxing the owner guard or guessing card metadata. The resulting binding SHA is `b70d553514ec0f496f692641315db01ef8799af145248fa911a431ab766b97b9`; the strict R163 native H&S cold receipt was independently checked (`fdf483b2e3e112a36d1e0db5dd19665842c4f031c5e57366d80bd14cccca566e`). See `tests/xgba_recover_gen79_registry.py`, using the exact existing fixture environment and the archived receipt directory layout in that test. The source authority path must be distinct from the new disposable owner path and is not written. This is historical recovery, not new gameplay evidence. A patched mGBA host is still required for a new uninterrupted cross-world transaction.
