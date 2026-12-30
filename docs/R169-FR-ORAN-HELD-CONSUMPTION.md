# R169: exact original FireRed native held Oran Berry consumption

Authoritative multi-world owner stays R163 generation79
`ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f`.
The modified mounted multi-world runtime was not available to safely test
held portability. This isolated original-donor test is not a transfer.

Exact owner-provided original FireRed SHA256
`3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac`.
Native item139, Oran Berry, row SHA256
`83ca30e0b308c0be3ced8d625c8dcbd33c9774f7cdc90a4edb994bdba934917e`,
description SHA256
`4aec265684a2eab032c53efee93275e1f9e8ca2976a6dd2aaacc20823a569673`,
native hold-effect1/parameter10, pocket5. Already reviewed **bag** semantics
remain `item:ORAN_BERRY`, single-use, unchanged. Held semantics are independently
origin-local/native-unmapped; no automatic held transfer or destination effect.

The R167 control fixture was re-used as the starter seed, SHA256
`402999cadcbadce92e29b4d7f46cead69799ca9101d2ac0fe7d5ddfd84116105`.
Only the encrypted held-item field and Pokemon/Flash checksums were changed
in the diagnostic copy, SHA256
`4d55f059241783e78aaa5db82da436611c5004f256ee38f5e9232f0f7d8f960b`.
This explicitly synthetic held item is not a naturally acquired item or native
Give. Native Bulbasaur Lv5 started at HP21/21 and the player walked to the
lab exit; the actual native rival battle triggered. Native Growl and Scratch
turns brought HP to 12 then 10/21. The native animation and text explicitly
said the Oran Berry restored health and native HP became 20/21. Continued
ordinary battle was lost; native story allowed loss and restored starter HP.
No externally-forced state, RNG, progression or battle damage.

First native run stopped before the overwrite confirmation had completed;
its unchanged Flash was rejected. Replaying the same native controller
sequence reproduced HP20/21 after Oran activation and completed the actual
native Save, including overwrite prompt. The native bank advanced 1→2,
held item139→0, same original PID/OT and provenance, same moves and XP135,
friendship70→69 (loss), three Potions and money3000 preserved. A separately
started original-ROM Continue shows the Pokémon summary item NONE, and
Flash SHA256 remains exact
`751237228e94160bddf836205cea50eaedc37e3ee930d18c000b6478f30991c2`.

No proof here of cross-game berry use, lower HP trigger timing beyond observed
10/21, native Give, natural acquisition, all items, or universal held effects.
Actual one-donor catalogue extraction now recognizes 307 records and five
reviewed held identities. Focused regression 34 tests: 32 pass, two optional
missing full donor/source checks skipped, zero failures. Private proof
contains exact saves and muted native screenshots; no ROM or audio.
