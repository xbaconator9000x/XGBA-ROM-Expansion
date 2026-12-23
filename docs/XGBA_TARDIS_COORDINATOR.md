# Native TARDIS coordinator (local-only CLI prototype)

The coordinator drives the existing modified mGBA native core, not a mocked
route menu. Prepare a UTF-8 TSV with one campaign per row: campaign name,
path to its reviewed patched ROM, path to its exact fictional arrival Flash.
Use literal tabs, not spaces, between fields; paths can contain spaces.
Omit campaigns you do not have. Empty lines and lines starting with # are
ignored. Run `xgba-tardis-coordinator --profiles` for exact cartridge and
Flash fingerprints. Odyssey is deliberately unarmed until a reviewed entry
profile is available. The FR/EE profiles use the earlier exact muted direct
fixtures; this does not claim the newest placement revisions are assembled.

```
xgba-tardis-coordinator --local-only worlds.tsv ghost-grey
status
step - 1000
step Start 8
step - 90
shot first-screen.ppm
quit
```

The other campaign cores do not advance while you play. A destination is
advertised only when its exact local images validated and its core mounted.
An actual guest menu selection emits an MMIO request. The coordinator checks
destination, generation and active executable identity, takes the request once,
drops any remaining held-key frames and changes active core. On first visit,
use the destination's native title/Continue. Returning resumes its suspended
native state; it does not use a warp or restart. The CLI supports frame steps
and private PPM captures. It is not a production UI or Android app.

All Flash starts from explicitly approved one-off fixture hashes and is copied
into independent writable memory files. Original inputs are never opened for
writing; even an in-game Save is discarded when the process quits. Nothing here
migrates shared Pokémon, items or story flags. There are no sidecar resource
callbacks. Do not use personal progress with this experimental mode; no
automatic save import or export.

Compile `integration/mgba/xgba_tardis_coordinator.c` against the existing XGBA
modified mGBA static library with the same generated includes, compile flags
and adapter as the direct-route native probes. A first native prototype ran
Ghost Grey → Radical Red → Unbound → resumed Ghost Grey in one process.
Its native frames were not retained across executor restart. The replay
below describes reproduction, not a claim that all directed routes or the
restored source revision were replayed.

```sh
python tests/xgba_tardis_coordinator_replay.py ./xgba-tardis-coordinator \
  gg-direct.gba gg-saved.sav rr-direct.gba rr-saved.sav \
  unbound-direct.gba unbound-shadow.sav new-screenshot-directory
```

This opt-in replay refuses wrong ROM, wrong Flash, duplicate campaign and
unreviewed Odyssey inputs, then drives authentic native selections for the
three-hop trip. Resume compares serialized native CPU/PPU + RAM, LCD and
Flash fingerprints before any frames are run in the resumed campaign.
Capture outputs must be private; never add ROM, Flash, or native art to Git.

## Restored build checks

The restored CLI linked with the native modified mGBA archive and reviewed
XGBA device/adapter. Six malformed or unsupported manifest inputs refused
before any native core started. The restored build also passed **three
genuinely executed, original ARM diagnostic cartridges**: refusal of
unarmed route 1, three real one-shot MMIO requests, no spill of held keys,
byte-exact volatile Flash and dormant native/LCD state, then resumed
the first core. These are synthetic guests, not three more campaign runs.

To reproduce, pass an ARM binutils directory and an executable compiler
wrapper that accepts a C source path and an output executable path and
links against the patched native mGBA setup described above:

```sh
python tests/xgba_tardis_coordinator_synthetic.py ARM_BIN COMPILER_WRAPPER new-scratch-directory
```

This test uses a temporary derived source with generated diagnostic profile
hashes. Normal launcher builds always use the reviewed profile table.
