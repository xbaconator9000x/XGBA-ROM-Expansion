# Native Heart & Soul / Radical Red round trip

The accepted private fixture validates native guest requests on the existing
XGBA MMIO protocol. It does not integrate the production launcher, migrate party,
money, inventory, progress flags, or share either cartridge's Flash.

1. Use the exact deliberately staged Heart & Soul selected-position test cartridge
   and matching fictional Flash accepted by the previous native transaction.
2. Generate the pinned Radical Red placement fixture from the source-only
   installer and approved local artwork. Install the route-7-only return script
   with `xgba_tardis_radical_red_return.py FIXTURE.gba RR-RETURN.gba TOOLCHAIN_BIN`.
3. Use a native RR Save made while the fictional player stands at Pallet (20,14),
   below the chosen phonebox at (20,13). The native proof uses the exact hash
   of the staged private fixture's Flash, not a user save or a hacked warp.
4. Build/link the C probe with the same patched mGBA core and provider
   used for the existing H&S/Emerald proof. The standalone CMake project under
   `integration/mgba/rr-probe` accepts `-DMGBA=/path/to/patched/mgba
   -DXGBA=/path/to/XGBA`. The XGBA input must be this repository checkout,
   which supplies the native probes and original provider files.
5. Run the probe with the two exact ROMs, their own copied private Flash
   inputs and a new output directory. Every capture is written with no overwrite.

## Verified behaviour

On the native Johto menu, Dimension Kanto is route 6. The provider consumes that
request once, authenticated against the mounted source digest and generation 1.
Only then does the host cold-Continue the separate native RR Flash. We read the
native Pallet layout pointer (`082dd4c0`) and actual save-block tile (20,14) before
allowing the next step. We walk right to (21,14), back to (20,14), and verify the
phonebox at (20,13) blocks northward stepping. Pressing A shows the real native
“Return to New Bark Town?” yes/no prompt. Yes submits route 7, authenticated
against the RR digest and generation 2; a second consumption attempt fails.

The dormant Johto CPU/PPU and LCD were identical before resuming. Both mounted
Flash copies were byte-identical to their respective inputs. An unarmed
stock-mGBA cold replay also opened the prompt but refused to leave RR with
“Johto is not ready. Your adventure is safe.” There are no unsupported shared
writes in this proof.

The RR native dialogue offers only the Home Johto return. It does not offer
arbitrary campaign-to-campaign destinations. The temporary dedicated graphics
slot was reviewed for static event references, not proved safe across all
dynamic RR scripts. Keep this exact fixture separate from public release builds.

Outputs contain no game ROM, original ROM dump, art input or save file.
