# Direct TARDIS routes: Hoenn ↔ Kanto

The native route ID identifies a **destination**, not a return-to-Johto
edge. Every TARDIS lists the six other destinations (plus Cancel).
The route graph has 42 ordered edges. The host arms only already-reviewed
available destinations, excludes the current campaign, and refuses
unavailable worlds; the menu does not promise an unverified cartridge
will be playable. H&S already had the six native options.

The two previously reviewed local EE and FireRed TARDIS ROMs are upgraded
using exact executable SHA, script anchor, and unused ROM-padding checks.
The EE script uses the engine's actual scrolling dynamic multichoice.
FireRed uses its actual native static list: the original 65 lists are
copied byte-identically to a relocated table with one new list and only
the two reviewed native table references updated. All other campaign,
map, sprite and ROM bytes remain untouched. The new Thumb request
code checks target bounds, current campaign, MMIO magic/version, the
destination ready bit and accepted status. No ROMs or artwork are in
the repository. Existing source installs can also opt into the authored
equivalent menu via `tools/xgba_tardis_direct_source.py`; that source
variant has not independently been compiled on this proof.

Exact private local ROM builds:
- EE direct `fcf389e92a3b8aeccb097e8852159b74874b76d7343c7816f2d337029d8319cf`.
- FireRed direct `19456f3b73fe97b92a5d0043c13436d1f77ed7c5a6c38ad8fffb2c02ed62e0dc`.

Native controller-only proof in the modified mGBA process starts
in post-intro Littleroot. Enter/exit the actual house to refresh the
object list, approach TARDIS, select Past Kanto, confirm, accept the
native guest's authenticated route 1 once, preserve the suspended
Hoenn core/RAM/LCD, mount native FireRed and Continue in Pallet.
Approach its TARDIS and select Past Hoenn, confirm, accept native
route 2 once, compare the unchanged suspended Hoenn state and resume
it. **No H&S core is mounted at all.** Both independent native Flash
files remain byte-identical. The native unavailable Future Kanto
selection and B Cancel produce no guest request.

`PASS_NATIVE_DIRECT_HOENN_KANTO_ROUNDTRIP from=2 to=1 return=2 johto_mounts=0 native_guest=2 exact_suspended_state=1 both_flash_unchanged=1`

This is the direct native travel witness on exact fictional empty-party
checkpoints. Shared mixed-species or PC changes are a **separate**
previous witness; they are not yet joined to this live three-title
transaction. The other four campaign endpoints and patched Android
frontend are not yet verified.

## Optional orange palette

The proposed parody recolour applies only the authored colour ramp to
Wade's exact local 32×48 transparent phonebox. Transparency, silhouette,
native graphics and the neutral baked-in ground shadow remain identical.
Only 20 bytes of the verified 32-byte palette differ in each native
ROM. The actual native Hoenn ↔ Kanto journey above was repeated with
the orange palette; both Flash files and suspended Hoenn state still
pass. The blue original remains preserved.
- EE orange direct `b6d7deb079dd421943ae12cb955815d286438a92568eec59bd5e50887d1e7f70`.
- FR orange direct `8e7b7b1319b8d5e988fc6463ed4917ab345ffe241beb42d716cb418445e7e38a`.

## Reproduce
Use private originals and the exact ARM binutils, not public ROM downloads.

```sh
python tools/xgba_tardis_direct_ee.py EE_TARDIS.gba EE_DIRECT.gba ARM_BIN_DIR
python tools/xgba_tardis_direct_fr.py FR_TARDIS.gba FR_DIRECT.gba ARM_BIN_DIR
python tools/xgba_tardis_orange_palette.py approved_phonebox.png orange_phonebox.png
python tools/xgba_tardis_orange_palette.py approved_phonebox.png EE_ORANGE_DIRECT.gba --rom EE_DIRECT.gba
python tools/xgba_tardis_orange_palette.py approved_phonebox.png FR_ORANGE_DIRECT.gba --rom FR_DIRECT.gba

# Use separate copied private Flash per invocation and an existing output directory.
xgba-tardis-direct-probe EE_DIRECT.gba EE_LITTLEROOT.sav FR_DIRECT.gba FR_PALLET.sav output
xgba-tardis-direct-probe EE_DIRECT.gba EE_LITTLEROOT_COPY.sav FR_DIRECT.gba FR_PALLET_COPY.sav negative --negative
xgba-tardis-direct-probe EE_ORANGE_DIRECT.gba EE_LITTLEROOT_COPY2.sav FR_ORANGE_DIRECT.gba FR_PALLET_COPY2.sav orange --orange

DIRECT_EE_ROM=EE_TARDIS.gba DIRECT_FR_ROM=FR_TARDIS.gba DIRECT_TOOLCHAIN=ARM_BIN_DIR python -m unittest discover -s tests -p test_xgba_tardis_direct_routes.py -v
```

**Muted terracotta variant:** user requested lower contrast to match
surrounding tiles. `--muted` uses a native roof-inspired ramp, preserves
the alpha mask and 15-entry visible palette, and changes only 22 bytes
of the native palette. Exact EE SHA
`a8f3ed0efc1919fefec81477857ada52a9f84c024c64fcdebcd3fa449f79c40e`,
FR SHA `886e909b2f88566cd0f6a84ef3723267d8ca7b97439de4b7f9f810ef15d3792f`.
Native direct replay with `--muted` passed unchanged Flash and state.
The original blue and saturated-orange variants remain available.
