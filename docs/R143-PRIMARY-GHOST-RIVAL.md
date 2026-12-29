# R143: actual Ghost Grey rival battle with imported Chikorita

The original R142 primary campaign continued from the exact gen46 owner
and native lab Save. Native party Switch placed the imported Chikorita
first. Attempting to leave the lab triggered the real mandatory Summer
rival event. Chikorita's H&S-derived monochrome **back sprite** rendered
during the actual battle. Growl was selected at PP39/40; the genuine
native battle text reported "Foe Rowlet's Attack fell!" and the opponent's
Startle reduced Chikorita's HP from 15 to 12/19. The intermediate Growl
PP38 is the expected consumed PP, not a separately captured current-PP
screen. This is proof of actual Growl use and effect, not of imported
Tackle execution.

The Normal attack cannot affect the Ghost-type Rowlet. Spiritle was
switched in normally and used native Startle five times, defeating Rowlet
at HP1/19. The battle explicitly awarded Chikorita and Spiritle
33 experience points each. Quilava did not enter battle. The native
post-rival event automatically healed the party and granted Pokédex access
and ten Poké Balls. The post-battle field RAM and later ordinary native
Save show all three Pokémon healed, with no changes to Quilava or PC.
No artificial rescue, forced escape, flag injection, party injection,
or RNG adjustment was used.

The native heal writes unused move-slot PP padding 35,35, even where the
move IDs are zero. The exact Ghost native card bytes are retained for
both species, without granting extra moves. H&S-origin Chikorita's
canonical projected card keeps zero unused-slot PP and exact original
trainer/met metadata, advancing only XP135→168, HP15→19 and Growl39→40
due to native battle and scripted heal. This H&S projection is
source-layout reviewed, but has not yet been exercised via native return.
Ghost-origin Spiritle remains the exact source-native opaque canonical
record, with only Ghost view, XP135→168, actual native Startle35/35
and Tail Whip30/30 and zero additional move IDs. EVs remain zero;
Ghost's native event gave no EVs. Level5, PID/OT, IV, nature, abilities
and actual stats remain unchanged for both. RR new Chikorita view and
any foreign Spiritle view remain unsupported. No general species or
move compatibility is implied.

Ordinary Save advances the native Ghost Flash bank4→5; independent cold
Continue restores the actual lab (6,8 group4 map3), with native party
Quilava48/48, Chikorita19/19, Spiritle19/19, correct original order.
Boxed foreign Ghost Rowlet, PC bytes, regional keys and dormant H&S/RR
banks remain exact. Shared bag transitions from empty to ten verified
single-use Poké Balls through the native reward, no Potion reappears.
The source includes exact fail-closed admission and regression
checks for bad snapshots, incorrect cards, stale/atomic failure and
unsupported views.

| Exact receipt | SHA-256 |
|---|---|
| R142 prior owner gen46 | 2ba554a4502eee528c5744972f416b8bdb362ce19f5036eb759aedf5e6f20e45 |
| Actual post-rival field RAM snapshot | adf20fbc0a28b621c401d3ceb797e4abdaccec463fb5a53828ce22e061e4730f |
| Native Ghost Flash bank5 | 61fe85af245a40aea2de681794424b4df9a53478371d470813cc276e29eb07c3 |
| Independent native cold | 7fb119719eea6fef01d5c7512ea9f6e7ffdb3c1d022bd7fa45a79ddecb66fe89 |
| New owner gen47 | 21bc3c38deb9020275ad3a1b458b24de7e2291f2a3a321531f04ed7f870ae781 |

Source-only checkpoint; private receipts, not raw ROM/assets, are required
for exact native verification. No release.
