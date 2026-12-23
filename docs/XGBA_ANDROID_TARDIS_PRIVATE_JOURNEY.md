# Private two-world Android journey (diagnostic, not a release)

Independent package `org.xgba.tardisprivate`; not an update to the synthetic diagnostic or any existing emulator. No ROM, save, copyrighted artwork or game data is bundled. No network or storage permissions are requested. The Android document picker reads only the individually selected files; copies are held in private cache. It never writes back to the user's source document. Native play is intentionally disposable; no save export or shared Pokémon/items or cross-campaign progression is enabled. Native game Save writes only the in-memory Flash copy. Force stop may leave app-private temporary files, not modify originals.

## Prepare the exact local inputs

Use the existing source installers and the selected-placement native source checkpoint, with locally owned games and approved artwork. The built prepared ROMs are **not** the raw originals. This is a strict digest-pinned first witness, not a general user-ROM patcher.

| Slot | Required exact SHA-256 |
| --- | --- |
| Prepared Heart & Soul (32 MiB; New Bark 23,11) | `d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c` |
| Prepared FireRed (16 MiB; Pallet 20,13) | `48c1875729bc41f70581ea609e3dacd97822c6a077867e740777d79605f9357c` |
| Optional reviewed fictional H&S Flash (128 KiB) | `ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83` |
| Optional reviewed fictional FR Flash (128 KiB) | `38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487` |

The prior muted direct FireRed variant SHA `886e909b2f88566cd0f6a84ef3723267d8ca7b97439de4b7f9f810ef15d3792f` (older phonebox placement) and current H&S native entry save SHA `729d8868fad52b3346d741e74c7cadd4c5a9eef8071a562dd2ff4c4e7b1d2424` are also accepted, matching the existing local coordinator profile. Use the earlier selected-placement source/build instructions, not arbitrary ROM patches. If exact saves are unavailable, leave them blank and play New Game on each world. The destination then boots its actual title screen and normal intro, not a synthetic warp. Different native saved ROM variants, user saves, and raw originals are rejected, not converted. Only Past Kanto is armed from H&S and Home Johto from FireRed. The guest menu must issue the authenticated MMIO request; there is no host shortcut. The inactive world remains paused and is compared byte-for-byte before resuming. Additional TARDIS routes and resource IDs are denied. Host test mode permits only authored synthetic guests in a separately compiled executable, never in the ARM64 Android build.

On the phone, choose both ROMs, optionally select reviewed test saves, start, use the D-pad and buttons to reach the New Bark phonebox, select Past Kanto; after the destination title/Continue, navigate to the Pallet phonebox and choose Home Johto. The displayed world label changes only on the checked native receipt. Wrong input is refused before any ready bit is armed. A native route failure stops the session without writing to original files. End private session discards campaign progress (no shared migration or export, no production use). Real two-world device acceptance remains open until native game input is independently tested on the phone.

## Local preparation without guessing file variants

If you still have the two earlier reviewed **prepared** local builds, no game source rebuild is necessary. This helper identifies the exact existing SHA-256 and either copies an already-selected prepared ROM or applies the authenticated location-only migration. It refuses a recognized unmodified original or anything else; it does not overwrite input files.

```sh
python tools/xgba_tardis_private_prepare.py --hns /path/to/hns-prepared.gba --firered /path/to/fr-prepared.gba --output ./phone-test
```

Copy the two newly emitted `phone-test/*.gba` files to the phone. In the app choose **Prepared Heart & Soul** and **Prepared FireRed**. Leave both optional saves blank unless you have the exact fictional saves named above. First start may require normal intro and title menus; earlier saved object templates need one real house enter/exit to refresh. Travel is native, not an external game selector.

If you only have the original H&S v2.0.6 and stock FireRed ROMs, do **not** point the Android picker at them. The current diagnostic does not patch raw originals. Recreating the exact earlier prepared builds requires the local authorized source trees, compiler and artwork from prior development. Follow the precise pinned stage records:

* [Professor introduction source checkpoint](https://github.com/xbaconator9000x/XGBA-ROM-Expansion/blob/92674bb2c10030028c6bb83e980e8c8b82506f2d/docs/XGBA_TARDIS_PROFESSOR.md): H&S upstream pin `167aa6d537b109bb229c231ddce4616974c4da71`; use XGBA installer scripts at **92674bb** before the selected-location changes. Install the base TARDIS using `xgba_tardis_hns_source.py`, then approved exact tall 32×48 art using `xgba_tardis_tall_art.py`, then the approved Professor 144×32 native sheet using `xgba_tardis_professor_source.py`. Build locally with the upstream original toolchain. The reviewed pre-location H&S build must hash to `89f9b26c57bfa20efb5c739aa4fcc5ee9e1a12a5b99af97224ea7e12937ca1ed`.
* [Direct-route source checkpoint](https://github.com/xbaconator9000x/XGBA-ROM-Expansion/blob/92674bb2c10030028c6bb83e980e8c8b82506f2d/docs/XGBA_TARDIS_DIRECT_ROUTES.md): FireRed upstream pin `ce6406d8c2eaf46d543c8a2606de0c3cb1951982`; use the original 32×32 locally approved sprite and `xgba_tardis_firered_source.py`, followed by `xgba_tardis_tall_art.py` with the local approved 32×48 sprite. Build ordinary local FireRed; the direct-menu binary patch requires SHA `a4c63532c555e9d1549de948fd673860f6d5483af9500bfba1cee4633f3330c2`. Then run `python tools/xgba_tardis_direct_fr.py FR_TARDIS.gba FR_DIRECT.gba ARM_BIN_DIR` followed by `python tools/xgba_tardis_orange_palette.py APPROVED_32x48.png FR_MUTED.gba --rom FR_DIRECT.gba --muted`. Expected muted SHA `886e909b2f88566cd0f6a84ef3723267d8ca7b97439de4b7f9f810ef15d3792f`.
* [Selected-placement source checkpoint](https://github.com/xbaconator9000x/XGBA-ROM-Expansion/blob/469076bb543411ffdae73086f76fbb83fc17082d/docs/XGBA_TARDIS_SELECTED_POSITIONS.md): the preparation helper above applies this exact migration. No build that differs from the expected intermediate digest is accepted.

The original local build artifacts were lost after the cloud-computer restart. These pinned source instructions describe the proven earlier build stages, **not a newly repeated raw-original-to-final build**, and exact reproduction requires recovery of the original private assets/toolchain. A simpler raw-ROM patcher and private complete artifact recovery are still outstanding. Do not substitute random ROMs or personal save files.

Private recovery check: the earlier FR tall dictionary checkpoint, applied to the exact stock FireRed ROM, reconstructed SHA `f5f3c48bbf34d3197cfce72f908d07280ab635368c59bffd1f8e84e202892c16`, not the later required `a4c63532c555e9d1549de948fd673860f6d5483af9500bfba1cee4633f3330c2` direct-menu input. It is deliberately refused. Intermediate artwork/revision recovery must precede a complete raw-ROM preparation workflow.
