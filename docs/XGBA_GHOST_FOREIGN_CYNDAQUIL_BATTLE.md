# R68 native Ghost battle and cross-origin condition witness

Exact private R54 natural post-starter laboratory save has the first Rowlet
obtained through native gameplay. The earlier R67 native two-card return save
is used only to stage the exact second Cyndaquil card into that older lab
checkpoint: it changes just native party count, second record and checksum,
not the native story flags. This avoids the R67 Pallet presentation fixture's
unfinished Oak intro creating an extra starter. This is a new native test
continuation, not a claim that the earlier complete TARDIS session continued
uninterrupted into this battle.

On the real exact R67 expanded Ghost cartridge, the controller selects the
second Pokémon and uses the native Party Switch, walks to leave Oak's lab and
triggers native rival Summer's actual Litwick battle. The original Ghost
native game runs its battle logic; the foreign Cyndaquil is true native slot
440, normal Blaze66, Fire10/10, native Tackle355/Leer43. Both native sprites
render. Native Tackle PP35→34, and the actual Ghost immunity message explains
why the Normal move does not damage Litwick. Leer PP30→29 and opponent's actual
defence stage6→5; further ordinary turns lower defence to3. Litwick's real
Ghost Flame damages Cyndaquil 20→14→9 HP. The dedicated foreign Oran Berry
(native ID52) acts at low HP and restores exactly 10 HP (9→19), with its actual
native item-name text, then held ID52→0. It does not use Ghost Candy Corn
(native ID139, which heals 30). No cheat inputs or scripted HP edits.

The native Party battle Switch sends Rowlet in, and its native Startle
defeats Litwick. Both participating mons gain native XP. Before ordinary
post-rival healing, native Cyndaquil has XP186, level6 HP21/22, Tackle33/35,
Leer27/30 and no held item. The ordinary game story heals HP and PP afterwards
(not the transfer tool); the actual native lab normal Save generation2→3
retains both exact IDs, Cyndaquil lead, XP186, Lv6 HP22/22, PP35/30, no held item.
The actual Rowlet native XP is169, Lv5 HP19/19. The native Save SHA is
a745928422ca7a4d78029336c48e0d0490e2d2282714f4c9bd8f0ee2f0e5dff1.
The player walks out to Route1 and encounters native Shuppet, runs, and saves
normally at (7,34). Exact Route1 native Save SHA
124bd050453a1aadf3c5c578d58f208c1ae2c093b2fd006be96505b8d9bc7ca1.

## Separately controlled outgoing damage test

All exact native Route1 encounters have Ghost typing. In a separate ordinary
native baseline replay from the actual route Save, the encounter selected is
Greavard Lv3. For a bounded Normal-target damage test, only the two identical
Greavard Lv3 roster rows are replaced in a disposable sealed candidate by a
real native Ghost Grey Miltank (species222). No levels, encounter rates or
battle mechanics are modified. This is a controlled fixture and its progression
is not used for the campaign. Additionally the dedicated Tackle animation
355 is pointed at the exact stock Tackle animation script already present in
Ghost (same 62 bytes as the authorized original FireRed ROM, confirmed by
hash-pinned donor comparison). The original native move33 animation and all
other move records remain untouched. Ordinary player movement triggers native
Miltank Lv3 with the same timing. Foreign native Cyndaquil Lv6 uses real Normal
Tackle: Miltank's native gBattleMons HP19→16 and PP35→34; Miltank Startle hits
Cyndaquil HP22→19. The fixture Flash is verified unchanged, no Save or
progression from the controlled encounter. Native screenshots and EWRAM
battle receipts checked.

The exact animation-only candidate SHA is
c630efd2e8e26f60c3cbd3a131ec996b1046ac28586c9d4e52df42f18cc2404e.
The disposable damage fixture candidate SHA is
97fa145d77a8244687d2bab55f9526160ddc89161348da3ea434a624d991a236.

## Source-side inverse projection (pending native RR handoff)

The exact ordinary native post-rival Ghost Save maps back to the persisted
origin RR record rather than aliasing species/item/move numbers. Cyndaquil
returns to its original native 155, held item stays consumed, native XP186 is
the same progress-seven in lv6 interval [179,236] in both games, exact source
catch metadata/ball/name/identity/IV bits retained (Ghost's projected trade
marker isn't copied into origin). Native Rowlet's canonical origin XP169
maps to RR projected XP168 at growth-class3 lv5 (RR threshold134, Ghost135);
the original source canonical Ghost raw Save remains the authoritative
origin receipt. Ghost native healed ordinary PP is reflected (only nonempty
move slots copied). Actual party order follows native switch, no duplicate.
The exact source-only new RR Flash SHA is
295527ffc97a909db0a54aa9aebc2d754912d4261f921e0df3326cb45557650c.
This is not yet a native RR arrival/cold-read proof. No unreviewed species,
later evolution or XP interval is accepted by this bounded inverse.

Reproduction: build exact R67 private candidate with owner originals; use
`tools/xgba_ghost_foreign_battle.py lab ...` with exact R54, R67 native Save;
run the R67 native diagnostic probe with the rival controller. For the separate
damage fixture, use `animation` with the owner-provided exact FR original and
`damage` on the verified animation build, then native damage controller from
the exact actual Route1 native Save. The three focused regression tests use
private receipts and exact ROM SHA checks. No raw game data is distributed.
