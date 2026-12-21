# Automatic rollover of new grids at real ROM capacity

The entry point takes a writable Porymap-format source/build copy and a
fresh output path. It does not take any map selector, address, manual
spill list, or edited sidecar:

```sh
python tools/xgba_porymap_auto_spill.py --source PINNED_PROJECT_COPY \
  --output NEW_BUNDLE
```

1. Discover appended legal Emerald layout grids automatically through the
   normal JSON and map files. Existing layout IDs are guarded. A new layout
   used by a room must be uniquely bound, a simple indoor room with
   reciprocal explicit warps, no seamless connections, native object
   events, map scripts, or coordinate/background scripts. New unbound
   layouts are eligible assets too. Unsupported edits remain native and
   count toward fixed ROM usage.
2. Produce a measuring-only native ELF using four bytes in place of each
   eligible .incbin grid, with the same generated table dimensions as the
   final build. Its highest real ROM-mapped file byte is the capacity
   baseline. No padded .gba length is used to choose placement.
3. Add exactly the aligned bytes of original grids in deterministic
   size-then-stable-ID order. At the first candidate that exceeds the real
   32 MiB capacity, declare the suffix external. Rebuild normally, with
   generated guards for eligible spilled destinations, and check its real
   linked end independently. Stable map and layout slots are not reordered.
4. Emit contiguous sidecar payloads beginning at physical file offset zero.
   Manifest logical addresses begin at/after the cartridge boundary; logical
   addresses are not physical file offsets. There is no prefix padding.
   Nonspillable content alone crossing the limit fails clearly.

The Porymap-format stress project comes from the included fixture tool. It
uses 510 distinct originally generated room grids, sensible walkable
aisles and placed shelves in normal layout records, not general-purpose
byte filler. These galleries are **standalone unlinked layout assets**,
not 510 traversable rooms. Cedar Room is the real linked indoor room
through Littleroot's lab door. We do not claim the release can spill arbitrary
sprites, code, scripts, tables, original retail formats, or seamless
maps. Native spill passes a pinned mGBA test, not a stock emulator or
physical cartridge. A missing pack during a save already *inside* a spilled
room is outside this checkpoint; this validates refusing the doorway from a
resident room. The measuring ELF isn't booted.

Use the source-only replay patch to build the matching native headless mGBA.
Its explicit compact replay mode separates true physical offsets from host
test fixtures that used sparse offsets. Use the local authorized Littleroot
Flash seed at (10,4). No cartridges, raw grids, sidecars or save files
are distributed in this checkpoint.

## Results from the actual link and playback

- No-spill control: the same authored source and all real layouts were
  offered to native ld; .rodata could not fit. Actual ROM memory region
  usage was 33,962,216 bytes (407,784 over).
- Measuring ELF: 26,783,136 base bytes, including constant-size table and
  the short stubs. The calculated all-resident sum differs from actual
  non-spill link by 16 bytes due to the fixed-probe native variant; the
  build independently remeasures the final executable.
- Automatic build: 481 resident and 30 external; final unpadded ELF
  payload 33,553,692 bytes (740 free), matching the spill-plan prediction.
  The 408,658-byte physical pack indexes every byte. Cedar is 338 bytes at
  physical offset 408,320, logical offset 33,962,752.
- Verified all 338 bytes in the live map at four native checkpoints.
  Walked into Cedar, moved around, exited to Littleroot and moved again.
  Mutating only Cedar's sidecar payload kept the player outside.
- The included native replay patch is research instrumentation. It only
  observes native coordinates, map RAM and normal key input; the emulator
  loading path is not supplied scripts or control events by the test.
