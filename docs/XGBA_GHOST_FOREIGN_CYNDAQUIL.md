# Exact private RR Cyndaquil foreign-slot diagnostic for Ghost Grey

The earlier R66 reverse TARDIS test held Cyndaquil in escrow because the exact
Ghost Grey cartridge's apparent spare species are native scripted objects and
standard Cyndaquil does not occur in its species roster. This narrower native
implementation binds an actual new species ID440 **after** the 440 existing
front/back/palette/icon rows, not a repurposed slot. It uses the original RR
origin pages in the same shared catalogue schema. Nothing is distributed with
donor ROMs, saves, graphics, or private record bytes.

The original species table prefixes, their bytes in the original cartridge,
all existing native species IDs and the original same-ID conflicting Ghost
species remain unchanged. Reviewed native table references are re-pointed to
copies with one extra row at the end; native icon/name/sprite/palette comparison
bounds admit the expanded slot. Only exact donor hashes are accepted. The
dedicated slot's native geometry is from the actual origin tables; authentic
front/back assets and icon are converted to the destination's monochrome
presentation while preserving silhouette. No existing palette is overwritten.

The exact R65 RR Cyndaquil has normal ability Blaze, Tackle and Leer, an Oran
Berry, and a level-5 beginning-of-level XP value **134**. The Ghost native curve
requires 135 XP for the same level, and projecting 134 verbatim causes the
native Summary's progress loop to underflow. Thus the reviewed exact level-start
projection is 135, while the persisted origin card stays 134. No extra levels
or experience are earned. More general per-level XP delta translation is not yet
implemented. Tackle receives dedicated zeroed native move ID355 (Ghost native
move33 is distinct Startle); Leer uses verified native43, Blaze native66.
Native item139 is Candy Corn (30 HP): the origin Oran Berry receives dedicated
blank target item52, with its own held effect parameter of 10 HP. No silent item
substitution. The target item uses the ordinary-item pocket to avoid raw native
berry indexing outside the berry-ID range; held consume/use/bag operations are
not tested. The original RR canonical card retains precise catch information,
while the limited native Ghost representation labels transfer as a trade and
does not pretend its regional Dex has an entry (number shows ???).

The initial private static projection is accepted by a real native Ghost party
and its actual Summary pages: Cyndaquil's original PID/OT, Lv5 nickname A,
female, FIRE, Calm, Blaze, HP20/20, native stats, Oran Berry, Tackle 35/35,
Leer 30/30 and authentic monochrome sprites. Original Rowlet remains exact.
The initial flash stays byte-identical through the Summary. Exact scoped build
SHA256 d927cc661dfe1aae8f2a0831b7d632797700e9ad4a6be2177d25056cbf01f4a5;
exact two-card projection SHA256 85eac04e5e33d267b4babdfba5f45ab59b2a4aea7cde6bd9257c48dd3a0651a2.
Native local progression beyond the exact level-5 fixture, hidden ability,
evolution, later learnset, machine moves, Pokédex, capture, battle animations
and mechanics are **not supported or verified by this diagnostic**. Do not
treat this as public full-party integration.

Private optional resident probe path: supply both `--foreign-catalogue` and
`--rr-return-save` in addition to the R65 `--party-icon` option. The prior
`escrow-return` remains a separate diagnostic. The new explicit `full-return`
command refers only to two-card native custody in this exact witness, not
general campaign support; its candidate/native digest is pinned. Source RR
Flash is persisted and read back before arming. At the native authenticated
reverse request the destination two aliases and Flash must agree exactly
after transaction, or rollback. The original Rowlet record is byte-identical;
Cyndaquil's canonical PID/OT and origin record remain exact in RR custody.

## Actual native R67 result

The final native resident roundtrip ran forward from Ghost to RR and confirmed
the previously reviewed exact R65 ordinary Save. Gold walked back inside the RR
phonebox, chose Future: Kanto and confirmed. The live native reverse transaction
committed both destination party aliases and Flash, preserving the original
Rowlet exactly and retaining Cyndaquil's origin PID/OT. Gold walked out in the
actual Ghost Pallet (25,14) after the native two-way phonebox flicker and fade,
with no boot/Continue in the uninterrupted session. The native Party and actual
Summary showed both Pokémon and the named Oran Berry and Tackle/Leer; the source
RR CPU/PPU and its exact original full Flash remained suspended. The native
Save menu then advanced Ghost Flash generation 1→2, preserving both projected
100-byte cards exactly. The normal native Save SHA256 is
8ca1eea453bc85f1cd6db132a3000012d2e68b163dc8e71948a3908f60830fe9.

An independent cold native Continue from that actual Save opened Party and all
three Cyndaquil Summary pages. All four screenshots were byte-identical to the
same-session native screens. The two live RAM aliases (gPlayerParty 0x02024284,
native SaveBlock1 at cold offset 0x020255a8) matched the exact native Save, and
Flash remained byte-identical. The user-facing screenshots were individually
visually inspected; the Ghost Dex number is honestly unknown, not aliased.
The exact private probes, native controllers, log and Save were retained in
owner-private evidence. This is native party/summary/save, not a verified
battle, generalised native progression or production release.

Focused native tests require owner-provided original input and receipt
directories (XGBA_R67_INPUT, XGBA_R67_PRIVATE, XGBA_R67_CATALOG,
XGBA_R67_NATIVE, XGBA_R67_ROUNDTRIP, XGBA_R67_COLD).
