# Odyssey native Flash cold acceptance

This is a native Save/Continue and authenticated route witness, not a normal
Odyssey story playthrough. The player's established story and two party Pokémon
came from the game's own opening. A previous private test-only doorway brought
the player into Talrega; no story flags or save bytes were authored. The regular
return ROM used for the save and all cold boots has the original story exits,
plus the tested phonebox and return request only.

1. Build the exact local return ROM documented in `XGBA_TARDIS_ODYSSEY.md`
   (SHA-256 `538241efdc1b630252c0ac83c532c10f4bc3375a669c350e0f18fc30145be38f`).
2. Restore only the private diagnostic *pre-save* state at Talrega (3:7, 14,15)
   when collecting the witness. In the regular ROM press Start, navigate two
   rows down to **Save**, select it, confirm **Yes** and wait for the native
   **Nyx saved the game** message. The private host scout cloned the game's
   resulting 128 KiB Flash. It contains one complete native generation (sector
   IDs 0–13), and no part of that Flash was created or rewritten by the test.
3. On a fresh mGBA instance mount only the regular ROM and the copied native
   Flash. Select **Continue** on the title screen and advance the native
   Continue menu. The game draws real Talrega and restores tile (14,15).
4. With the same patched mGBA static core as the diagnostic test, compile
   `xgba_tardis_odyssey_cold_probe.c` beside `xgba_tardis_first_trip.c`.
   Run it with five arguments: pinned H&S ROM, copied H&S Flash, regular
   Odyssey return ROM, copied native Odyssey Flash, and new output directory.
   It starts Heart & Soul, selects Talrega and validates the route5 request,
   opens the regular Odyssey ROM on a fresh core and uses its own Continue
   menu, checks movement and the exact Talrega landing, and validates route7
   (one-time, exact cartridge digest and generation). The suspended H&S
   CPU/PPU, LCD, and both native Flash copies are compared byte for byte.
5. Independently compare both private input Flash files before and after the
   run with `cmp` or SHA-256. Reuse new output folders because screenshot
   creation is deliberately exclusive.

The cold destination has no savestate input of any kind. This does not test
natural story travel to Talrega, cross-world party/items or arbitrary Odyssey
saves. The Flash seed, pre-save state, ROMs and all art are excluded.
