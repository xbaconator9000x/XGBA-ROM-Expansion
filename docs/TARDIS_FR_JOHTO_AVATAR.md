# Exact local FireRed Johto overworld appearance

`tools/xgba_tardis_fr_johto_avatar.py` imports the actual H&S Gold and Kris
normal walking/running pixel frames and native palettes from a user's own
reviewed source ROM to the already-reviewed prepared FireRed cartridge. It
contains no pixel payloads, and refuses any donor or target hash drift. It
checks native descriptor pointers, dimensions, palette tags, frame sizes,
erased allocation span, and every modified byte. It creates separate palette
tags so original NPCs and special-mode artwork remain untouched.

Local tested output SHA256 `0251e560d500708d4e52a298dfbd69abc7074053799eb40be2b2f7ee7977018f`.
Native cold Gold proof: actual fictional FireRed Pallet arrival Flash, exact
local mGBA core, input `idle1000 Start1 idle90 A1 idle180 A1 idle180 idle180 A1 idle400 B1 idle400`;
then native Right16 idle30, Up16 idle30. Three separate native LCD screenshots
show Gold in front, sideways and back poses, with the existing Pallet map and
NPCs. Flash remained byte-identical after navigation. Source sprites and
native frames were visually inspected at game size. No save input modified.

Kris frames exist in the local binary, but changing only the trainer gender
byte in a male native save did NOT change the already-saved overworld player
object: it remained Gold indoors and outdoors. This is NOT a verified female
world travel result; actual female native introduction/appropriate player
object reinitialization remains necessary. Running, surf, bike, fishing,
battle backsprite and authenticated cross-world transport with this new exact
ROM variant have not yet been tested. Existing exact coordinator allowlist
has not been broadened pending verification.

## Female follow-up, actual native introduction and cold save

Fresh blank Flash, ordinary native intro and explicit GIRL selection, new
fictional trainer/rival names, native walk downstairs and out of Pallet house.
Actual native Kris renders in front, sideways and back with distinct native
colors, and a normal native Save produces valid generation 1, gender 1, SHA
`d01b97beabe48668cdcdda958ca44b17480970e5f81d31508ff18c5b8e43bb1d`.
Fresh-process cold Continue shows Kris at native Pallet and entire Flash is
byte-identical. This resolves the female ordinary native avatar proof; prior
mismatched saved-object diagnostic remains an actual guest integration issue.

## Authenticated native Gold travel and selected saved avatar correction

The exact coordinator admits the avatar-adapted FireRed SHA in the private
saved-checkpoint bridge only. Existing `tests/xgba_tardis_fr_acquisition_integrated_replay.py`
was run end to end with the exact new cartridge:

```
PASS_NATIVE_TARDIS_FR_ACQUISITION 3 authenticated transfers generation4, 10 global identities, LV9 persisted, exact entire FR 131072B cold Flash
```

Actual native screenshots show Gold entering Pallet and returning at the
phonebox after visiting H&S. The ordinary starter/rival story and native Save
replay are intact; all original input ROM/Flash bytes unchanged.

Independent male and female native Pallet arrival saves revealed the normal
saved player ObjectEvent graphics ID at SB1+0x6a5. `xgba_tardis_fr_avatar_save.py`
validates exact native object prefix, active player local ID and normal-walk
mode; only changes 0↔7 and the checksum if incoming trainer gender differs.
Unknown/mismatched mode refuses. Changing only SB2+8 was insufficient;
adding the reviewed ObjectEvent byte produces actual native Kris on fresh
cold Continue from the original male-arrival fixture. Three walking views
and byte-exact Flash after native navigation passed. The common native
shared transition now calls this adapter. Synthetic roundtrip and refusal
tests passed. Female H&S guest source itself is not yet exercised; test used
a clearly labelled controlled destination diagnostic. Running and special
modes remain original where not visually tested; not a full avatar suite.

## Full selected female native guest route

Fresh ordinary H&S female introduction, settings/clock, mother, Elm native
Cyndaquil selection, actual Potion gift, walking to New Bark phonebox, native
Save generation2 SHA
e949afdc6097c6cd745693072a78941c2905179ca98c370694b50b3268f66e02.
No diagnostic warp or staged roster for this female route.

Actual modified mGBA shared coordinator H&S → FR → H&S → FR:
ordinary female Johto source, same native trainer identity and normal sprite
in Pallet, native walking and two native Kanto Saves, Home: Johto through the
actual guest menu, cold Johto showing Kris and Cyndaquil, direct revisit
to Kanto showing Kris in front of the phonebox. All three destination Flash
images exact against independently recomputed projections. Revisited FR entire
131072-byte Flash exactly equal to departed FR SHA
eb0be5fda86274aa632637e11c46cd61c6a1f2b598fbb09bc1c59b053e7f7de4.
One globally owned native Cyndaquil, Potion1, both identity and original H&S
owned roster/box records exact; H&S full Flash differed only five previously
empty-party scratch bytes (0xff→0) and section CRC. True no-loss ownership.
Native input sequence recorded in test xgba_tardis_kris_native_replay.py;
manual interactive run verified. Initial stock-arrival saved event list lacked
the inserted FireRed phonebox on the first map cold boot; an ordinary lab
enter/exit regenerated native map objects, restoring the box. This is a
just-identified first-arrival usability issue; no claim instant return from
the first old saved object list.

## First-arrival phonebox correction (verified)

The old stock native arrival has an empty native saved ObjectEventTemplate
slot 3 at SB1+0x928, with no inserted TARDIS. The authored phonebox template
exists in both a fresh prepared native arrival and the later native refreshed
map. `first_phonebox()` populates that exact previously empty 24-byte template
for reviewed stock arrival SHA only, at New Bark-independent Pallet (6,8).
It validates native bank, geometry, empty slot, native checksum and mutation
allowlist, without adding a fabricated runtime object. Actual native movement
now spawns the phonebox normally as the camera approaches: walk east to
x21, down to y14, left and face up. No lab or other map reload is needed.

Independent automated `xgba_tardis_kris_native_replay.py` after the fix:

```
PASS_NATIVE_KRIS_AVATAR 3 authenticated transfers generation4, exact native FR Flash, 1 global Cyndaquil, Potion1, female identity
```

All 12 FireRed source regression tests pass. This verifies only the exact
prepared native FR arrival, not an arbitrary stock/hack donor or an arbitrary
saved map position. No user ROM/save was modified or exported.

## Both native battle throwing backsprites (verified)

`xgba_tardis_fr_johto_battle_back.py` accepts the exact previous FR overworld
avatar output and authorized original H&S, validates native sheet and frame
pointers and back palette entries. Gold source 0x71a068 / palette 0x713fc8,
Kris source 0x718068 / palette 0x713fa8; both actual H&S 64x64 raw four-frame
sheets inspected with their real native palettes. FR has five native throw
frames with idle first. Native index map `(3,0,1,2,3)` uses genuine H&S
idle, windup, raised arm, release, idle; last reuses existing frame rather
than fabricating extra art. Keeps native FR animation frame descriptors and
timing, strictly isolates two battle palette pointer rows, no front portraits
or other art replaced. Exact local output SHA
c8d8f859ac6a8b8541a4f409950f47245b50daab839fd80fedfd201235b61b6b.

Actual native male rival battle from authentic previous FR starter checkpoint
and actual female from authenticated H&S arrival, normal native Oak escort,
Bulbasaur acquisition and first rival battle. Captured both player idle,
windup, raised and release frames, native ball release and Cyndaquil enters
battle. Individually inspected native LCD frames, genuine H&S palette and
original sprite style. Left edge crops moving trainer as normal FR animation
slides the trainer out; not artwork clipping. No mock overlay or synthesized
art. The exact private shared coordinator variant is added; integrated replay
start/return validation is running. Female battle was genuine gameplay on
verified incoming female Flash but independent local cold process, not the
same continuous guest process for this battle-specific variant. Other
special overworld modes not validated here.

Battle-avatar exact variant independent complete native Gold and Kris
authenticated regressions both passed (3 trips each, generation4, FR full
Flash exact cold, respective 10 and 1 global identities). Gold native rival
level increase retained.

## Immediate pre-starter departure, zero-owned proof

Naturally generated native female H&S after clock/mother and first house
exit, before Elm starter, ordinary Save SHA
e09260da28d0e0a02a9a816ade29cddcf8c0ed72ac3b38e789a031c4af620012.
Native source at phonebox approached and saved again. Shared canonical accepts
zero party only if all canonical box slots empty, and only H&S/FR routes.
Owned but incompatible party still refused; no silently empty projection.
FR receives no injected starter or premature Pokémon menu flag. Actual native
Pallet menu has no Pokémon, actual direct walk to phonebox, ordinary native
Save, authenticated Home Johto and cold Continue. Both destination complete
Flash images exact against separately recomputed projections; both native
parties and PC empty; zero canonical ownership. This is a genuine first
departure before native starter selection, not a staged zeroed save. Other
worlds and newly acquired first non-Johto Pokémon are not claimed in this
initial empty-route proof.

## First native Kanto starter as sole owned Pokémon (verified)

Continuation of same actual zero-owned H&S→FR→H&S→FR native session:
normal Oak escort, original Bulbasaur selection as first and only mon,
ordinary native rival battle and native Save, authenticated Home Johto.
H&S native summary shows Lv5 Bulbasaur, original trainer, Grass/Poison,
Overgrow and met Lv5 in PALLET TOWN. Native party and follower render;
native H&S ordinary Save generation3, then authentic guest return to Kanto.
All five native destination projections independently recomputed exactly.
Final canonical ownership=1 from 0, no duplicated starter and no initial
seed, exact full original Kanto raw100 record after native story battle;
entire final FR Flash identical to sole starter FR native departure SHA
3f2a5ab576c7252d41a0ed573c4cd97fc9d3eaba2c6764c0464782e0acb09331.
When first true foreign Pokémon arrives into a naturally empty H&S save,
only the original native first-party menu flag0x0890 is set; exact native
checksum and change-mask validated. No other local Elm/story flags set.
Actual native H&S party/UI and ordinary save proved. Whether the native Elm
starter event gives an additional Johto starter afterward remains untested;
the localized menu flag may also be read by game story scripts. Other worlds
still refuse this empty-canonical local-only custody until reviewed.
