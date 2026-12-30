# R165: actual original H&S TM17 Protect policy differs from source metadata

Authoritative multi-world state remains unchanged (R163 gen79, SHA256
`ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f`).
No gameplay state from these isolated witnesses is promoted.

The exact owner-authorized original H&S 2.0.6 cartridge
(`cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191`)
was run in muted native mGBA. A duplicate of the existing native New Bark
starter save (`47ed04f66c053a279a3df4056224ecfb30fee3ef2368a269cc187bc6c14f2adf`)
provided a normal level-5 Cyndaquil. This was explicitly a disposable
synthetic item fixture: added the two TM item slots and the affected native
SaveBlock1 checksum only, with no new story flags, level, party, or progression.
It was **not** natural TM acquisition.

Actual controller inputs opened the native TM bag and tried incompatible
Giga Drain (TM19, item600); Cyndaquil was not compatible and the TM remained
visible. Then in a fresh two-TM copy (fixture SHA256
`981c45594435ca84cc5da3c176ccea477725a208702a685d7dfb56b491388925`)
the native party menu taught TM17 Protect (item598, move182). The game
reported learned successfully, and both TM slots stayed in the bag.
Ordinary native Save completed bank4→5; verified raw slots 598×1 and 600×1,
unchanged identity, location, XP, HP/stat fields, unrelated party blocks;
only Protect PP10 in a formerly vacant third move slot and native friendship
70→72 differed. Independent cold native Continue displayed both TMs again
and Summary showed Protect PP10/10. The complete cold Flash matched the
saved Flash byte-for-byte,
`8ee6146129fb1056f5dd44a48f87ae1299155189bb40e423ec0d0dac316e4329`.

This differs from the pinned source extractor (which expected
`I_REUSABLE_TMS FALSE` and declared all Johto TMs to be single-use). The
generated source snapshot is left intact as source evidence. The generic
runtime profile now treats Protect as regional-local unless the exact
original mounted H&S ROM bytes are authenticated; only this exact witnessed
runtime then exposes Protect as reusable. Both reusable and consumable
canonical Protect stacks fail closed when the runtime is not authenticated.
Neither direction converts consumable to reusable. The modified multi-world
H&S mount and the other TMs remain unverified by this witness; no assumption
that all are now reusable is made. This is not a broad native adapter release.

19 focused existing/new tests ran: 18 passed, one optional source-checkout
regeneration skip, zero failures, including actual exact donor hash/row
verification, bad runtime refusal, both-direction escrow tests, actual
native save checks and cold byte identity. Source-only checkpoint; no ROM,
audio or native Flash in Git. Owner-private receipts are separate.
