# R140: actual sidecar Growl, native mutation, and return to Johto

Starting from the exact durable R139 Radical Red owner (gen39), the player
used native Continue, walked normally to Route1, and encountered a wild
level-2 Zigzagoon. In the actual native battle menu the player switched
from Quilava to Chikorita. Zigzagoon's Tackle lowered HP19→17. Chikorita
selected the imported Growl (mounted native ID829). It obeyed; native
LCD showed “CHIKORITA used Growl!”, its ordinary orange sound-wave
animation, target stat animation, and “The wild Zigzagoon's Attack fell!”
The next Fight menu showed Growl39/40, not 14/15 or a reset to full.
Zigzagoon's subsequent attack lowered HP17→15. The player escaped and
fled a second ordinary Bidoof encounter with Quilava while walking back.
There was no injected PP, damage, battle state, flag or trainer identity.
This verifies this actual low-level command with the same trainer and zero
badges; it does not establish every obedience/level-cap behavior.

Ordinary RR Save at Pallet's phonebox advanced bank14→15; stable and
independent cold snapshots agree. Compared byte by byte with the prior
actual native card, the only Chikorita changes are PP byte53 40→39 and
current-HP byte86 19→15. Both Pokémon and the boxed Ghost Rowlet remain
the same identities; other party bytes, PC, regional key pockets and shared
bag remain intact. RR XP134, level5, IV/EV, nature, ability and friendship
are unchanged.

The exact native observation admits revision3, preserving the authoritative
H&S origin card's original New Bark Town, OT, met level, ability, XP135,
tera/extension and other data. Native H&S Growl ID45 retains max40 and
current39; the native cached damage header is 4 (max19-current15).
H&S packed checksum is regenerated using the native record codec.
This is a scoped review of real exact card changes, not broad PP/HP inference.

The player then selected the actual native phonebox RR→H&S route. Both
dormant native peers were checked before staging, and the combined C
guard, full readback and atomic owner transaction passed. Native H&S
resumed with no post-request boot/reset and walked out normally. Native
party and summary panels showed Chikorita Lv5, HP15/19, Tackle35/35,
Growl39/40, Bashful, Overgrow, XP135, original OT Ra ID46510 and original
NEW BARK TOWN provenance (the RR generic foreign trade wording does not
alter the canonical data). Its native Medicine pocket was empty.
Ordinary H&S Save advanced bank12→13; independent cold Continue verified
all native aliases and the exact revised card. Canonical generations
39→40 (mutated RR Save)→41 (native H&S admission)→42 (native H&S Save).
The preceding owner remains intact. Ghost Chikorita still has no reviewed
view: no Ghost admission or new species/box/evolution support is claimed.

SHA-256 private receipts, not raw distribution:
- R139 original owner: d86f82f4ddebffea728712d411e94cca5fde3e6ba739bf987712a22bd004ea1b
- RR ordinary native Flash: 0b765500345713c2b940893c45be110d3b5b26963e757b55fc26fe7e37a95c76
- RR cold snapshot: b3fb5040595595cfe74758e7fe89a08a7c7f08ad4fb612ca16c67c1ae3f0550c
- RR mutated owner: 22b887b022401a7eebbddf0ea907bca3cd0c691ab1fc3d68e67430cb2827866c
- H&S staged native candidate: d5e374df28bb7768e9dff4a838456ab78cf8063b9ce2d183b1c2628e0b642fd2
- H&S arrival owner: 229f585de5088989ea17461150b2a63048815e9fe943bb3748158dcef330ce03
- H&S ordinary native Flash: 0b7dd6b4698e9b621bcbb7873e0f112710c42cb580125ce8b314e85d52edbb91
- H&S independent cold: 0fb448cebe66510c88d024e3960610aa092f99daf054820e9e203115bd4e571a
- Final canonical owner: 55f2efa40569e721d780cb3523761c26499c4c3295e909f1f777698f1f55e627
