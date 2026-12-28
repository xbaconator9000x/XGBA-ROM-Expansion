# R124 draft: native cold-loaded return witness

**Source-only candidate; no native run has been recorded for R124.**

The R123 actual normal Save closed Radical Red at Pallet (20,15,3,0),
native bank 6 and canonical generation 2. The exact owner receipt is
`6bae4f2d92c6ac8774d41d819a302c02cd2e3849e6683e7e3fb8e80d0a29c086`.
Its raw native Flash is `464cc987714fa513cbd9d3cb38ad622d0d785e59055c4239f8f2b90c22075b23`;
Ghost's dormant original Pallet Flash is `2032e92991ad54bb38fbf16d9d0ebf68b7b228c59565a7757c59220745e036c7`.

Recover the exact original private R123 owner file before running this
witness. Where previous transient files no longer exist, reconstruct it
using R123's existing authorized native acceptance runner with --save and
compare the exact receipt; do not synthesize Flash/positions or change a
guard to match a failed run. Inputs remain private: original GG/RR donors,
the four R71/R73/R74/R76 private receipts, exact selected R105/R106
cartridge images, and pinned patched native mGBA core from R123.

```sh
PYTHONPATH=tools python tools/xgba_resident_portal_accept.py PRIVATE_RECEIPTS SELECTOR_DIRECTORY NATIVE_CORE NEW_PRIVATE_R123 --save
PYTHONPATH=tools python tools/xgba_resident_portal_return_accept.py PRIVATE_RECEIPTS SELECTOR_DIRECTORY NATIVE_CORE NEW_PRIVATE_R123/owner.json NEW_PRIVATE_R124
```

The new witness copies the trusted R123 owner into a fresh private output.
It performs an actual independent native Continue and verifies no change.
The player moves north by normal input and performs a genuine ordinary
Radical Red Save at (20,14). The original strict portal admission still
requires a committed Pallet Save: it is not relaxed for off-portal saves.
The player boards physically, selects Future: Kanto in the native menu,
confirms, and resumes the previously dormant native Ghost world and walks
out within the same mounted host. A normal southward step and ordinary
Ghost Save must produce native bank 6 at (25,15). At every commit, assert
exact canonical identities, all shared and local bag records, exactly one
new receipt and the untouched peer Flash. Independently cold-continue the
final Ghost field with the RR peer boarded at its actual Pallet Save;
verify the owner, checkpoints and original private input stay unchanged.

No native core, owner, saved-state or route guards changed in this draft.
The return runner is intentionally restrictive to the reviewed actual
R123 checkpoint. An acceptance failure is reported as such, not a reason
to substitute inputs or claim generalized game coverage. Images created
by the runner are private native LCD evidence and not part of this source
commit. No protected audio, assets, raw ROMs or save files included.
