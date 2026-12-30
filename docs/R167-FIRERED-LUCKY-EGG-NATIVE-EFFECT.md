# R167: original FireRed Lucky Egg origin-native XP effect

The primary multi-world owner remains generation79
`ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f`.
No actual world travel or primary state mutation occurred in this milestone.

A paired disposable native test used the same naturally obtained FireRed
Bulbasaur from R166. The exact owner-authorized original FireRed 1.0 donor
`3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac`
was played in muted mGBA. Both synthetic diagnostic item fixtures had three
Potions; one additionally had Lucky Egg×1, and the only byte differences
between the paired starting Flash were that item slot and native checksum.
No Pokémon, story flag, progress or RNG was altered. The items were
diagnostic fixtures, not actual acquired items.

Native Bag→Give equipped Lucky Egg via the ordinary party UI. Both arms
walked away from the starter table and triggered the real native rival
battle. Bulbasaur defeated the same rival level-5 Charmander, each reaching
one HP before victory and using no Potion. The itemless control displayed
69 XP, while the Lucky Egg arm displayed 103 XP, matching floor(69×3/2).
Both initial XP values were 135. The resulting saved XP values were 204
and 238 respectively, resulting in Lv6 vs Lv7; the latter naturally
learned Leech Seed with valid 10 PP. Both had the same EV gain, trainer
identity, original Pokémon identity, regional prize money (3080 from
3000), three Potions intact, and verified native Save bank1→2. Lucky Egg
was in the held slot (197) and not in the bag after native Give; it was
retained through the battle. Independent cold Continue again showed Lv6
with ITEM NONE and Lv7 with ITEM LUCKY EGG; both complete cold Flash files
were byte-identical to their actual ordinary native Saves.

Control Save SHA256
`04ed72560d5145f4ed9218b2c9c38c0db27e9b71c7be71b7ebe4ff436bf046a3`;
held Save SHA256
`cb3d07c8d476cfb668030db35758da811f9036fec5ca546b03158979875dbe66`.
The exact source catalogue now includes explicit origin-only FireRed
held:LUCKY_EGG identity and a native behavior evidence record gated by
original ROM, complete item row, description, and native effect 40/0.
No equivalent H&S/Unbound/Ghost/other item or effect is inferred even
from same item names. Destination remains native-unmapped and transfer
policy origin-local; the bag rules are unchanged. The new helper neither
writes native Flash nor enables runtime item effects.

Actual one-donor catalogue entrypoint extracted all 307 FireRed item
definitions with four reviewed held identities, including this exact
evidence for Lucky Egg only. The native witness/Pokémon card checks and
focused catalogue/compatibility regressions: 27 tests, 25 passed, two
optional skips (eight-donor union unavailable and pinned-source
regeneration); no failures. No ROM or audio in source or private
proof. This is one bounded original donor effect witness, not a general
held-item port, cross-world activation or blanket XP policy.
