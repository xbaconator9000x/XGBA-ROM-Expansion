# Ghost Grey 1.0.5 direct monochrome candidate

Exact privately provided 32 MiB donor SHA256 `2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c`. Approved source orange phonebox SHA256 `867036bd7e2564d8e412ab6283a0761f9e9efb3c95233d789f6fbd2be9732612`; deterministic neutral-luminance recolor of its 15 indexed colors for monochrome Ghost Grey, no claim of a separate explicitly approved raw monochrome PNG. Candidate `9d1fc1b401d60913913daa031a6c05fbcf96067492073d3bd7414a39975f08f2`, same ROM length. No copyrighted ROM bytes, image or saves distributed.

Uses previously reviewed native Pallet Town (3,0) placement (25,13), standing approach (25,14). Exact current donor map/geometry/event list/graphics/palette/menu and original save behavior guards. All 152 original graphics entries, 19 palette rows including original zero row, and 69 menu rows preserved in cloned tables, native new ID152, palette tag111c, explicit table sentinel, new native menu69 (six other worlds plus Cancel). Original authenticated Thumb request exactly matches prior Ghost direct emitter pin. Original cartridge bytes outside seven pointer patches, single graphics-bounds byte and reserved erased tail are checked byte-for-byte. No existing actor IDs or menu rows replaced.

Reproduce privately: `python tools/xgba_tardis_ghost_grey_direct_mono.py DONOR APPROVED_ORANGE PRIVATE_OUTPUT`. Source-only optional test: `python -m unittest discover -s tests -p test_xgba_tardis_ghost_grey_direct_mono.py` (set XGBA_GHOST_GREY and XGBA_APPROVED_ORANGE to verify exact real input). Independent native driver `tests/xgba_tardis_ghost_r52_probe.c` uses existing resident test helpers and local patched mGBA static core. It accepts only exact candidate, mounts blank volatile Flash, allows natural input and private LCD/Flash captures, reports native map coordinates and verifies authenticated request when armed. Native initial boot/title/new-game callback 0x0812eb11 was observed before environment reconnecting; no natural field arrival, rendered monochrome phonebox, ordinary Save or actual authenticated route is claimed yet. Existing historic diagnostic-warp route evidence is not a replacement for this independent run. Do not register candidate or assume stock FireRed live ABI until verified.

## Natural native opening and route acceptance

The exact candidate was executed in the pinned patched mGBA core, starting with blank Flash and ordinary controller input only. The actual intro, name-entry screens, bedroom (4,1), downstairs (4,0), Pallet Town (3,0), and native approach at (25,14) were traversed. The monochrome phonebox rendered beside the building and the native START → Save menu created generation 1. The exact 128 KiB save digest is `0eb8e50081a6b04b3ce2ca5d2b404dc51c259b8f2106a5f0c83e58fc5aec5a5f`; party count zero, correct native map and location. The native destination menu displayed Past Kanto, Past Hoenn, Dimension Borrius, Dimension Talrega, Dimension Kanto, Home Johto and Cancel. Choosing Past Kanto issued a single authenticated native target 1 generation 1 request; the probe rejected duplicate/mismatching requests. No ROM warp/debug seed was used. This is source-world departure evidence, not a completed six-resident transaction or proof of cross-world Pokémon/Bag transfer.

To reproduce, configure the focused CMake project `integration/mgba/gg-probe` using `-DMGBA=/path/to/patched/pinned/mgba -DXGBA=/path/to/XGBA-ROM-Expansion`, build `gg-probe`, then run the binary against the locally built exact candidate from a new private output directory with `tests/xgba_tardis_ghost_r52_controller.txt` piped into stdin. Output paths are relative to the private directory and created exclusively. Expect native save generation 1, the pinned digest, and PASS AUTHENTICATED NATIVE REQUEST. No copyrighted input or save included. The private native save and raw LCD evidence were backed up separately.

## R53: saved native Continue readiness

The same private gg-probe accepts an optional second argument: the exact
ordinary R52 save (hash pinned). Mounting copies it into volatile Flash. Run
the probe with the exact candidate and seed, feeding
`tests/xgba_tardis_ghost_r53_continue.txt` to stdin. With normal controller
Continue (no intro replay, warp, or direct RAM writes), the core reaches the
native field callbacks and Pallet map beside the phonebox. The readiness
assertion checks both callbacks, map layout, coordinates and byte-exact Flash;
the controller verifies authenticated Past Kanto selection and unchanged
Flash again. This establishes prewarming an actual saved Ghost destination,
not shared party/bag projection or a completed six-world handoff.
