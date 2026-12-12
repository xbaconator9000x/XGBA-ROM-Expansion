# Real map sizes on the 10,240-cell native map buffer

The native loader checks `(width + 15) * (height + 14) <= 10240`; dimensions are in 16×16 metatiles, not pixels. Bounds are verified directly in the original ROM loader code, and maps are ranked by dimensions from each original ROM's actual map-group pointers. Only installed nonnull map headers count; unused layout-table entries are not candidates. This audit did not measure dynamic combat/graphics heap or universal runtime safety.

| Tested release | ROM map-group table byte offset | Referenced maps | Largest map(s), dimensions | Raw | Padded | Spare |
|---|---:|---:|---|---:|---:|---:|
| Pokémon Emerald US | 0x486578 | 518 | Routes 124, 126, 127, plus each underwater counterpart, 80×80 | 6,400 | 8,930 | 1,310 |
| Pokémon FireRed US v1.0 | 0x3526A8 | 425 | Diglett's Cave B1F, 85×80 | 6,800 | 9,400 | 840 |
| Pokémon Heart & Soul v2.0.6 | 0x12DF5A4 | 560 | Route 47, 120×61 | 7,320 | 10,125 | 115 |

H&S next: Whirl Islands Descent, 70×101, 7,070 raw / 9,775 padded; Whirl Islands B1F, 86×80, 6,880 raw / 9,494 padded. FireRed next: Seven Island Trainer Tower outside, 120×40, 4,800 raw / 7,290 padded. Route 47 would exceed the cap by 20 cells if one row were added at its current width. Split oversized routes into separate maps rather than relying on renderer fallback.

## Exact input and cross-check notes

| Release | SHA-256 | Loader arithmetic ROM offsets |
|---|---|---|
| Emerald | a9dec84dfe7f62ab2220bafaef7479da0929d066ece16a6885f6226db19085af | 0x87E32–0x87E44 |
| FireRed | 3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac | 0x58A1E–0x58A30 |
| H&S | cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191 | 0x1509E6–0x1509F8 |

Emerald and FireRed map group ordering and every assigned layout size were cross-checked against pret's decompilation layouts. H&S named anchors New Bark (00:00), Violet (00:02) and Goldenrod (00:04) have exact matching grid bytes in the corresponding H&S source maps. Route 47 is 00:1D, original header ROM offset 0x12DA434, layout ROM offset 0x1245440; its name, section, and dimensions match the named H&S source map. The same method validates named Whirl Islands anchors; the H&S source build ROM itself is not the released donor and was not substituted for it.
