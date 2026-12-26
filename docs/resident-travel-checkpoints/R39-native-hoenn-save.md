# R39: native Hoenn opening, normal Save, phonebox approach

Status: reproduced the exact R37/R38 candidate, verified an ordinary new-game save and reached the native phonebox dialogue. No authenticated Hoenn request, third resident arrival or three-world transfer is claimed.

- Reviewed EE source: 79dd436920845ebc145577649de624f65298c209.
- Candidate ROM SHA-256: 28df2e04f464104eb08801c6f96738916a3577b7872140c96bafdefef3786afc.
- Candidate ELF SHA-256: 96aa901726c1a1cc1a97d51e4c5b9949798c5e7d89cf185d1e171c196b94936a.
- Native gameplay: Birch opening, name entry, truck, mother, clock, TV and first exit into Littleroot. Normal Start menu Save -> Yes. Canonical read_roster and sector checksums verified generation 1, map group 0, map 9 (Littleroot Town), coordinates (5,9), empty party. Private diagnostic Flash SHA-256 9edd674b6e1745096b73677c76dea7b1e3931cafe3325c243a596c4473e15d84. Flash is not distributed.
- `R39-opening-save-phonebox.controller.txt` contains the combined native replay. Expansion of the R38 opening section alone yields 265 commands and 24605 input frames. Strip comments, expand repetitions, split tokens and change '=' to space for the existing controller syntax. The last walk/interact displayed "The phonebox hums..." but no mailbox request was validated.
- Independently checked EE ELF layout: gMain 0x030066d0, gPlayerAvatar 0x020015c4, gObjectEvents 0x020015f4, save block 2 pointer 0x030051d0, save block 1 pointer 0x030051d4, storage pointer 0x030051d8, callbacks 0x08191119 and 0x08193c89. gPlayerPartyCountPtr at ROM 0x08c7d284 encodes 0x02031b54; party pointer at ROM 0x08c7d288 encodes 0x02031b64. No production hash pins were changed.

## Resume the unfinished integrated test

Use the prior R37/R38 deterministic source recipe. The cloud executor disconnected immediately before the dedicated native probe linked, and its uncommitted source was lost. To reconstruct: adapt the reviewed `tests/xgba_tardis_fr_r32_native_probe.c` for this exact EE candidate, mount world 2, set entered, arm target 7/generation 1; start with blank Flash; replace FR-specific checks with candidate-specific EE layout validation. On native ordinary Save, require section 0/1 signature 0x08012025 and increasing generation; require map group 0 / map 9 and verify the private output. Each native frame must check XgbaTardisTake for target 7, generation 1 and exact digest, no duplicate, and require earlier Save. Native probe has not yet linked/run.
  
For the patched mGBA source build, copy the pinned mGBA tree to private scratch and run `python integration/mgba/apply_warp_renderer.py <scratch-mgba-source>` before linking; use the actual local CMake binary, not its Python shim. Only after native prewarm and authenticated request succeed, validate Hoenn guest-specific bag/party/identity/field/Flash mirrors for the exact candidate. Build the integrated resident itinerary from the existing five-world shared coordinator and R33-R36 native bridge diagnostics, not from an unreviewed layout.
