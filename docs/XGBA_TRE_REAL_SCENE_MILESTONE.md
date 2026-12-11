# One actual Team Rocket Edition scene

This extends the authored Rocket Camp test without changing its acceptance
bar or treating it as evidence for a full campaign import.

- Donor: user-supplied Team Rocket Edition English 3.06, exact SHA-256 pinned
  by the existing R36/R37 provenance. The selected donor room is group 8,
  map 2, original layout 907. Original NPC local ID 6 has a small, bounded
  one-time item gift and repeat branch. The private exporter preserves the
  room, both tilesets, original object record, script branches and dialogue
  bytes. It rejects ambiguous imports and unsupported command graphs.
- The scope is one interaction. Keep the other original events and warps out
  of the compatibility run unless explicitly mapped. Foreign script pointers
  are evidence, not executable Emerald addresses. The next adapter must
  resolve the NPC's original graphics and palette, map its reward by meaning,
  and map its source claim flag to isolated persistent state.
- Success requires the real room and NPC graphics from the external pack,
  physical menu and d-pad input for the trip, the original gift interaction
  (a verified, explicitly translated subset is acceptable), refusal of a second
  claim, and the same reward and isolated state after flying home, stock
  saving, and restarting the emulator. Provider missing must refuse clearly.
- **Current phase: original runtime verified.** A disposable save placed the
  native donor player outside the original entrance; emulator inputs entered
  Burned Tower, walked to the exorcist and verified its gift and repeat dialogue.
  The visible south-facing OBJ tile bytes and hardware palette match the pinned
  original frame and palette byte-for-byte. The other eight frames are pinned
  from the same source picture table, not verified direction by direction.
  The disposable Emerald runtime fixture now passes the native checks below. The source uses three layers per
  metatile (24 bytes), proven by the next independent asset boundary in
  both tilesets. The updated extraction and offline composite preserve all
  three layers; the composite is not an emulator capture. Do not upload the ROM, extracted pages,
  original dialogue, scripts, game graphics or test Flash files.

Run `tools/xgba_tre_scene_preflight.py --help` for local-only use. The pinned
source's compresSmol decoder supplies the original 4bpp tile order; the
preflight checks its declared output size and keeps each private page within
16 KiB with an independent SHA-256 digest.

## Port preparation

In a private original-ROM capture, every one of 418 visible tile words per
layer matched the corresponding hardware BG tilemap: donor words 0–3 on BG3,
4–7 on BG2 and 8–11 on BG1. Preserve this ordering; flattening can erase
foreground occlusion even if a still image appears similar.

`xgba_tre_room_port.py` prepares seven authenticated runtime resources and
compacts only the room's metatile IDs. The supported room retains both
movement bitfields and all twelve tile words of each referenced metatile.
The 640/384 source graphics are losslessly rechunked into two 16-KiB native
destination pages. The guest staging helper validates every page before
marking the room available and scopes renderer lookup to its destination
map. The opt-in Emerald fixture uses the same Fly and Flash witness paths as the
authored camp test, while retaining independent donor resources and a separate
claim flag. The J&J project is not involved.

## Verified in the disposable Emerald build

- Pack on: native Fly lands at (14,5) in the Burned Tower room. The real
  D-pad reaches the exorcist. Its displayed OBJ tiles and RGB555 palette
  match the authenticated source data (with native lighting applied).
- The gift is the move Will-O-Wisp, not the foreign item number. This pinned
  Emerald config lacks that TM, so this private fixture appends it as TM51
  without reassigning the existing TM item IDs. The short dialogue uses
  equivalent stock Emerald commands; it is not a foreign script interpreter.
- Interacting again takes the repeat branch without increasing the count.
  Stock Fly home, Save, and a new mGBA process's title-screen Continue leave
  exactly one Will-O-Wisp TM and the isolated claim flag. A second Fly trip
  after that cold Continue took the no-reward branch again without rewriting
  a byte of the original Flash save.
- Pack off: the Fly selection refuses before warp. The player cancels and
  regains control in Littleroot without a reward or claim flag.
- Only this scene is wired up. No full campaign import, public ROM, Flash,
  donor graphics release, or real-hardware claim.

Private workflow: extract source pages with `xgba_tre_scene_preflight.py`,
prepare `port-private.bin` with `xgba_tre_room_port.py`, build the reversible
`xgba_tre_emerald_fixture.py` overlay, and pass its unchanged ROM/ELF, identity and
pack to `xgba_tre_native_acceptance.py`. Use the pinned patched mGBA build.
Never commit the private input directory.
