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
