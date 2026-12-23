# Real two-world coordinator replay after fixture recovery

Baseline `ed3192efdb525ee3836e53556e9bb8749500729d`. Both locally rebuilt
ROMs were byte-identical to their original reviewed clean direct builds.
The fictional Flash seeds were made anew by **normal game inputs**; their
new hashes are independent of the historical acceptance Flash.

| World | Direct ROM SHA-256 | Recreated native Flash SHA-256 |
| --- | --- | --- |
| Unbound | `b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa` | `a11ffbee1b188a5130d27e71572f0a3272f6606d0e3f69b8c101421a1f95b74d` |
| Radical Red | `4b4390c126e2806a1d69e4f428b45794e048bec27dac31e21308eb97c0118feb` | `ee9c25a84497248673ac87586e47746ca06f5dda333e0fe281893a996d32d43d` |

Unbound used original v2.1.1.1 native intro through ordinary Save, generation
1 at Shadow Base group4/map10 (3,4). Radical Red selected the starter
normally, battled the rival, walked from Oak’s Lab to the door in Pallet,
and used the normal Save UI; the native section 1 footer verified generation
2 at group3/map0 (20,14). Those are the standing approaches, not the rendered
object coordinates. Save generation was read from the native Flash structure
after in-game Save; no save bytes were rewritten to force an identity.

The general coordinator cold-Continued Unbound, refused the unloaded Hoenn
selection and travelled through the actual native menu to Radical Red
(route6, generation1). Radical Red cold-Continued at Pallet and selected
Borrius in its own menu (route4, generation2). Same coordinator process,
no Johto mounted, both real Flash fingerprints byte-identical; Unbound
resume retained exact native state and LCD before a normal D-pad move.

The coordinator now clears the destination buffer before native state
serialization when calculating a **diagnostic** fingerprint. mGBA does not
write all reserved/conditional bytes (for example, nextIrq when no interrupt
is scheduled). An uninitialized hash could differ while the actual
suspended core, screen and Flash were intact. The passing replay still
asserts native CPU/PPU/RAM bytes, LCD and Flash independently.

No shared party, flags, items or writes. The reset recovery is a real
**two-world** acceptance, not a restored three-world GG replay or graphical
product. Current selected Emerald and Odyssey still have no new coordinator
acceptance in this witness. See source docs for the non-redistributable
private fixtures and their recipes. Do not publish either ROM, Flash or art.
