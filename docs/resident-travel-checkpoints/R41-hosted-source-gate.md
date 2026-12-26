# R41: source-only hosted integration gate

The local cloud environment again attached read-only. This checkpoint adds build wiring for the exact public pinned mGBA library, the R40 three-world executable and a ROM-free live-plan mock. A branch-only GitHub Actions workflow runs the focused source suite, the approved D dialogue tests, and a native host compile/link of both diagnostic executables. It executes only the generated synthetic mock bus test, not the real three-world executable. It neither accesses private ROMs nor uploads binaries, saves, game assets or credentials.

## Test scopes

- Hoenn mock: candidate/profile, correct first native position, identity, party mirrors, encrypted item pocket, exact PC span, plan/readback/rollback, foreign/tail/local-key/story/PC-header/stale bytes refusal.
- Johto mock: existing trainer identity, one party record change and all five bag arrays (including medicine spanning the native section boundary), plan/readback/rollback and PC/identity/tail/stale mirror rejection.
- Both mocks use synthetic section metadata, not real canonical Pokémon records/checksums. The canonical Python bridge must validate both real Flash snapshots before the live planners. These tests do not establish native gameplay or a shared PC across the three worlds.
- Exact public mGBA pin fd9dc5c2cbf234365068855851107e762fc6211b; apply_core_patch already includes the warp renderer hook. No second application.

Reproduce locally on a writable computer:
```sh
mkdir -p upstream
git clone https://github.com/mgba-emu/mgba.git upstream/mgba
git -C upstream/mgba checkout --detach fd9dc5c2cbf234365068855851107e762fc6211b
python3 integration/mgba/apply_core_patch.py upstream/mgba
cmake -S integration/mgba -B /tmp/r40-build -DXGBA_MGBA_CHECKOUT="$PWD/upstream/mgba"
cmake --build /tmp/r40-build --target xgba-tardis-r40-three-resident xgba-tardis-r40-live-plan-test --parallel 4
/tmp/r40-build/xgba-tardis-r40-live-plan-test
```

No actual compiler result at authoring time. Hosted outcome needs to be checked separately. The native acceptance path remains R40 corrected first Hoenn save, actual resident trip and independent gameplay mutation receipts. Continue with real local user-supplied inputs only.
