# Native authored route oversized-grid guard

This opt-in candidate targets the pinned RHH native scripted `warp` command before it requests effects or writes the destination. It checks native hidden border cells (15 horizontal, 14 vertical) as part of the fixed 10,240-cell work map. It leaves the origin and physical movement unchanged if refused. It does not resize RAM and has not been applied to warp-door, Fly, seamless camera edges, or imported campaign transaction hooks; those are separate entry points. Original compiled map IDs are assumed valid. The adjacent native wait after this opcode is bypassed only for a refused warp (no transition callback will release it).

The existing RHH sidecar pack authoring command now rejects oversized source layout geometry before opening assets or creating the output directory. Split oversized open routes into smaller maps. Equality is valid; checked dimensions include 25×242, 241×26 and 625×2. Source-generated overflow control intentionally bypasses the authoring check to test the native guard.

For an explicitly opted-in pinned Emerald build, the established source adapter accepts
`--native-warp-grid-guard` together with `--build`. This does not change any default build
or automatically modify other engines. The native benchmark uses the same adapter transform
through its explicit `--guard` flag, then verifies a real scripted warp and Save/Continue:

    python tools/xgba_native_capacity_fixture.py PRIVATE_GUEST GUARDED_OUT --count 24 --overflow --guard
    python tools/xgba_native_capacity_acceptance.py --private GUARDED_OUT --emulator PATCHED_HEADLESS --out PRIVATE_WRITE --count 24 --overflow --flash FRESH_PRIVATE.sav
    python tools/xgba_native_capacity_acceptance.py --private GUARDED_OUT --emulator PATCHED_HEADLESS --out PRIVATE_COLD --count 24 --overflow --flash FRESH_PRIVATE.sav --cold
    python -m unittest discover -s tests -p test_xgba_native_warp_grid_guard.py

Corrected disposable native fixture starts on the authored route only with empty Flash. With valid Flash, stock title and Continue run. Hardware timing, all warp variants, imported visits, and mixed battle pressure are not established by this proof.

## Verified native result

PASS_XGBA_NATIVE_GRID_GUARD_COLD layout=809 saved_xy=30,8 physical_control=1
XGBA_NATIVE_CAPACITY_BOUNDARY attempted_cells=10246 from=809 published_layout=809 map_external_reads=0 hash_serial_delta=0 failed_reads=0
PASS_XGBA_NATIVE_GRID_GUARD native_save_layout=809 saved_xy=30,8 sectors=14 target_reads=0 physical_control=1
PASS_XGBA_NATIVE_CAPACITY layouts=24 laps=1 transitions=46 unique_pages=72 unique_bytes=583296 streamed_bytes=1132128 library_bytes=617824 total_provider_reads=142 live_map_reads=47 primary_loads=47 secondary_loads=47 graphics_granted=94 graphics_released=94 graphics_refused=0 frame_boundary_page_resident_peak=16384 frame_boundary_gfx_pending_peak=2 peak_exact_page=16384 peak_exact_gfx_stage=21472 peak_exact_simultaneous_scratch=32768 primary_vram_bytes=16384 secondary_vram_bytes=5088 heap_free_min=66336 heap_largest_min=66336 heap_samples=2276 frames=14814 frame_mean_ns=367516 frame_max_ns=3071887 frame_over_16_67ms=0
