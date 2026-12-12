# XGBA native authored resource capacity

This is an opt-in, source-only benchmark. Use a disposable copy of the same pinned RHH Emerald guest used for the native overworld bridge, and build the existing patched mGBA headless target from this checkout. Nothing here is a production save, ROM, donor pack, or a replacement for retail game renderer limits.

    python tools/xgba_native_capacity_fixture.py PRIVATE_GUEST PRIVATE_OUT --count 24 --overflow
    python tools/xgba_native_capacity_acceptance.py --private PRIVATE_OUT --emulator PATCHED_HEADLESS --out FRESH_EVIDENCE --count 24 --laps 2 --overflow
    python3 -m unittest discover -s tests -p test_xgba_native_capacity_sizes.py

All routes are native D-pad walking into in-game scripted warps. The initial layout is only a generated fixture boot. Each ordinary warp is only counted when the map bytes and both graphics pages are independently fetched from the provider, live grid hash is correct, two distinct external tile markers actually reach VRAM, the complete-read count increases exactly once per kind, and page/graphics leases and DMA settle correctly. Failed provider reads are not a successful native sample. All host wall-clock timings are for uncapped emulate-one-frame on the local CPU, not console FPS or hardware timing.

The respective resource lengths are measured independently: total bytes touched does not mean simultaneous residency; exact scratch includes leased page + outstanding graphics upload allocations; minimum free/contiguous heap is sampled, not a universal guarantee. Display confirms actual BG tile bytes transferred, not full VRAM utilization. The suite is field-only; other tests cover battle and save, but those features do not count toward this benchmark.

## Format and compatibility controls

The private accepted RHH pin stores the stock Petalburg secondary tile bank as FastSmol, with 159 genuine tiles (5,088 bytes). A previous legacy-only first-byte check silently used its stock ROM graphics even when the provider had the correct bytes, invalidating strict coverage. The narrow candidate obtains the original decoder size for supported native tile encodings (legacy GBA LZ or compressed FastSmol tile modes), then checks exact engine bank extent and full 4bpp-tile alignment.

    python tools/xgba_native_capacity_formats.py PRIVATE_OUT PRIVATE_LEGACY legacy
    python tools/xgba_native_capacity_formats.py PRIVATE_OUT PRIVATE_PADDED padded

Run the acceptance launcher with each private manifest, four layouts. Legacy inserts a decoder-verified private, fixture-generated legacy stream into unused ROM padding; padded ships a provider resource one tile longer than the declared extent. Padded must be refused, and cannot satisfy strict external coverage even if ROM fallback displays the map.

Connected maps are separate: the pinned native seamless camera edge reloads only secondary graphics; merely changing the primary tileset descriptor does not reload primary graphics. Therefore distinct layout-keyed external primary pages are not interchangeable across a seamless edge without new compatibility validation or a native reload path. Keep field sweeps on authentic full native warps; preserve the edge case as a separate compatibility regression, not capacity success.

To reproduce the unequal-primary seamless case, add fixture `--seamless` (do not add `--shared-primary`), use four hosted layouts, and expect a refusal at coverage validation for the first native edge with geometry and secondary read once but primary not fetched. As a separate control `--seamless --shared-primary` reproduces the same behavior with shared compiled descriptors.

## Native results (private XGBA, pinned RHH, patched mGBA)

```text
PASS_XGBA_NATIVE_CAPACITY layouts=4 laps=2 transitions=12 unique_pages=12 unique_bytes=89088 streamed_bytes=289536 library_bytes=89088 total_provider_reads=40 live_map_reads=13 primary_loads=13 secondary_loads=13 graphics_granted=26 graphics_released=26 graphics_refused=0 frame_boundary_page_resident_peak=16384 frame_boundary_gfx_pending_peak=2 peak_exact_page=16384 peak_exact_gfx_stage=21472 peak_exact_simultaneous_scratch=32768 primary_vram_bytes=16384 secondary_vram_bytes=5088 heap_free_min=66336 heap_largest_min=66336 heap_samples=529 frames=2904 frame_mean_ns=392799 frame_max_ns=3120425 frame_over_16_67ms=0
PASS_XGBA_NATIVE_CAPACITY layouts=8 laps=2 transitions=28 unique_pages=24 unique_bytes=178176 streamed_bytes=645888 library_bytes=178176 total_provider_reads=88 live_map_reads=29 primary_loads=29 secondary_loads=29 graphics_granted=58 graphics_released=58 graphics_refused=0 frame_boundary_page_resident_peak=16384 frame_boundary_gfx_pending_peak=2 peak_exact_page=16384 peak_exact_gfx_stage=21472 peak_exact_simultaneous_scratch=32768 primary_vram_bytes=16384 secondary_vram_bytes=5088 heap_free_min=66336 heap_largest_min=66336 heap_samples=1299 frames=7762 frame_mean_ns=370244 frame_max_ns=1831036 frame_over_16_67ms=0
PASS_XGBA_NATIVE_CAPACITY layouts=24 laps=2 transitions=92 unique_pages=72 unique_bytes=583296 streamed_bytes=2241984 library_bytes=583296 total_provider_reads=280 live_map_reads=93 primary_loads=93 secondary_loads=93 graphics_granted=186 graphics_released=186 graphics_refused=0 frame_boundary_page_resident_peak=16384 frame_boundary_gfx_pending_peak=2 peak_exact_page=16384 peak_exact_gfx_stage=21472 peak_exact_simultaneous_scratch=32768 primary_vram_bytes=16384 secondary_vram_bytes=5088 heap_free_min=66336 heap_largest_min=66336 heap_samples=4543 frames=29536 frame_mean_ns=379936 frame_max_ns=24675457 frame_over_16_67ms=1
PASS_XGBA_NATIVE_CAPACITY layouts=24 laps=1 transitions=46 unique_pages=72 unique_bytes=583296 streamed_bytes=1132128 library_bytes=617824 total_provider_reads=142 live_map_reads=47 primary_loads=47 secondary_loads=47 graphics_granted=94 graphics_released=94 graphics_refused=0 frame_boundary_page_resident_peak=16384 frame_boundary_gfx_pending_peak=2 peak_exact_page=16384 peak_exact_gfx_stage=21472 peak_exact_simultaneous_scratch=32768 primary_vram_bytes=16384 secondary_vram_bytes=5088 heap_free_min=66336 heap_largest_min=66336 heap_samples=2275 frames=14813 frame_mean_ns=372529 frame_max_ns=7017946 frame_over_16_67ms=0
XGBA_NATIVE_CAPACITY_BOUNDARY attempted_cells=10246 from=809 published_layout=810 map_external_reads=0 hash_serial_delta=0 failed_reads=0
XGBA_NATIVE_CAPACITY_BOUNDARY_RECOVERY dpad_returned=0 current=810 expected_healthy=809
PASS_XGBA_NATIVE_CAPACITY layouts=4 laps=1 transitions=6 unique_pages=12 unique_bytes=89088 streamed_bytes=155904 library_bytes=89088 total_provider_reads=22 live_map_reads=7 primary_loads=7 secondary_loads=7 graphics_granted=14 graphics_released=14 graphics_refused=0 frame_boundary_page_resident_peak=16384 frame_boundary_gfx_pending_peak=2 peak_exact_page=16384 peak_exact_gfx_stage=21472 peak_exact_simultaneous_scratch=32768 primary_vram_bytes=16384 secondary_vram_bytes=5088 heap_free_min=66336 heap_largest_min=66336 heap_samples=267 frames=1499 frame_mean_ns=356886 frame_max_ns=1192004 frame_over_16_67ms=0
boot page map=1 primary=1 secondary=0 failed=1 too_large=1
capacity first failure lap=0 step=0 from=786 expected=787 actual=787 xy=0,8 serial0=1 serial=2 external=1 gen=16 failed=0 p=0 s=1 m=1 pending=0 resident=0
```

A 32×203 room occupied 10,199 padded cells and loaded correctly. The next 32×204 room asked for 10,246 cells against the 10,240-entry native padded backup and published an unusable target header without any map bytes accepted. The LCD displayed fallback trees across the room and return via D-pad never triggered. This is a confirmed fail-open layout admission bug, not a provider transfer failure or an observed crash.
