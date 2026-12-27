# Additional native Monomyth origin in Radical Red

The sealed diagnostic now mounts Ghost Grey Rowlet, Monomyth Pelagecko and
Monomyth Caroot simultaneously in three independently checked vacant native
slots 252/253/254. Caroot's page is read from the same full 402-definition
Monomyth origin-sidecar (plus exact Ghost Rowlet pages), not a replacement for
the previous Pelagecko definition. The keyed, reviewed additional binding
specifies explicit source/native ability and move IDs and reserved regions;
unreviewed or occupied slot requests refuse. Caroot uses authentic origin
front/back first-frame native tiles and normal/shiny palettes. Only the
disposable native lab rival encounter species is changed. No unsupported
held item, evolution, full learnset, icon, or universal binding is claimed.

Exact private candidate with native H&S Gold avatar:
004a5bd010562bfedf639c5e14d8a590da083a8d7dbec85459d035c0b29f776f.
Both origin images and ordinary source native Flash are unchanged. Actual
native rival scene on the exact private target shows the H&S Gold back throw,
the genuine Ghost Rowlet and Caroot. Native RAM before/after one turn:
Rowlet native alias252, Scrappy83, Grass/Ghost, PID3807359465 unchanged,
Startle PP35→34, HP19→19. Caroot native alias254, Oblivious12,
Grass/Grass, Lv6, HP22→17, Growth PP20→19, Attack and Sp.Atk stages 6→7.
The observed target mechanic is the destination's regular Radical Red Growth
effect. Target projected Flash remained byte-exact, no ordinary Save.
This is an additional *cold native diagnostic*, not a new TARDIS transfer.
The earlier live Gold transfer with Pelagecko is already verified separately.

The native silent GIF contains 409 four-native-frame LCD samples coalesced
losslessly to 265 frames, 27.39s; every decoded pixel and frame duration was
verified against capture at 2× nearest-neighbour. Source owner ROM/save and
native captures are private, never included here.

Reproduce the third binding using the exact owner-provided inputs:
`python tools/xgba_rr_additional_monomyth.py GHOST_ROM MONOMYTH_ROM RR_ROM GHOST_SAVE RR_SEED SMOL_DECODER PRIVATE_CATALOG NATIVE_PROBE --hns HNS_ROM < tests/xgba_foreign_rr_battle_controller.txt`
from a fresh private directory with `frames/`. The existing native probe
can provide native captures; the actual R88 witness used the exact pinned
mGBA libretro core (SHA1ebfd9fe60ead75a5f949b617775a38febffd0cc13ac4f0eef14ab9cc1b6602f)
and matching input sequence; its native state format version7 EWRAM span
0x21000..0x61000 supplied the independent native before/after RAM reads.

Exact fixture regression: `PYTHONPATH=tools python -m unittest discover -s tests -p test_xgba_rr_additional_monomyth.py`. Set
XGBA_R88_MATCHUP_INPUTS, XGBA_MONOMYTH_DONOR, XGBA_SMOL_DECODER,
and XGBA_HNS_DONOR for the private actual receipt.
