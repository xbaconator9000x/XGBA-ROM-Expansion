# Native CFRU 58-byte boxed records: RR 4.1 and Unbound 2.1.1.1

This checkpoint proves a **native binding codec**, not a cross-title species/move/item converter. The owner ledger still supplies and validates an exact already-reviewed full party appearance; its canonical conditions are retained while boxed. Do not register a new canonical revision until the native PC withdrawal has happened and passed the verifier. Unknown ROMs, reserved IDs, eggs, mail and unsupported persistent fields fail closed. The evidence does not establish all 420 slots, other versions, a live cross-world transaction or the four-world-matrix scenarios.

## Ordinary native round trip

Each run used an isolated in-game Pokemon Center PC on the exact authorized visual runtime, two ordinary menu deposits, ordinary Save, fresh independent native Continue, both ordinary menu withdrawals, ordinary Save, and a second fresh native Continue. Initial test-only Flash uses a reviewed Continue position to access the PC; it is not a claim of reaching the location during native progression. Unbound's Bulbasaur is a deliberately fictional test card, not an in-game catch or transfer; its initial PP is depleted and it carries an Oran Berry, one PP Up, and varied nonzero IVs/EVs. No primary owner state or user save was modified.

| Runtime | Save generations | Native packed slots | Diagnostic creatures |
| --- | --- | --- | --- |
| Radical Red | 21 → 22 → 23 | 0, 2 | Quilava, Chikorita (held Oran); existing slot 1 Rowlet unchanged |
| Unbound | 1 → 2 → 3 | 0, 1 | Cyndaquil, Bulbasaur (held Oran) |

All four actual 58-byte deposits match the encoder exactly. All four withdrawn 100-byte cards match the expansion and native restore behavior, including identity, item, experience, met data, moves and bonuses, IVs and EVs. Native withdrawal restored Bulbasaur's PP from `39/40/23/0` to `42/40/25/35`; the last byte is this engine's expected scratch PP for an empty move slot, not a move or a canonical pre-deposit resource. Each phase compares all 33,744 native PC bytes and occupied party records against the valid on-cartridge Flash bank in RAM and after independent cold Continue. Unrelated PC bytes are unchanged and the full initial storage is restored after withdrawal. Capture settled Flash, not the save animation's transient partially written bank.

Cold native Flash SHA-256:
- RR deposit: `a0b58d5f1debf6450f6b81e7bbb0c32fb9c7ff15ec69890a9631b78fc63e785d`
- RR withdrawal: `ea8da3b37e3d09b59a712e418276034018fbe0e583161287ec00fc1fd72e238e`
- Unbound deposit: `45df16ad8388c75b98b59dfb984e0b5496bb611981c689773e364314e01066ce`
- Unbound withdrawal: `338ecfda4d1b01d30b3091b5733c963e4cc2cb664fa14434871ed1163ec326c5`

`PYTHONPATH=tools python -m unittest discover -s tests -p test_xgba_cfru_compressed_box.py` passed all three focused groups. The read-only `tools/xgba_cfru_box_native_receipt.py` independently matches both before/after native proofs against their format-validated Flash and snapshot inputs, including rejection of unexpected storage changes. The user-only proof archive contains disposable diagnostic saves, native captures, and test receipts, not the original cartridge images or primary save. Archive SHA-256 `1f48edeb0f4684d4c5a21dc4b8ce592b80dddc9f9d4a7dce51cd5c7c783d5174`; repository deliberately contains code and this receipt only.
