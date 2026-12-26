# Five-world continuous shared native saved-checkpoint proof

Actual modified mGBA coordinator, one process, eight authenticated TARDIS
requests, no forced hub for inter-region journeys. Diagnostic/private fixtures,
not a full playthrough or Android acceptance test.

- H&S → Emerald Expansion, generation 2
- Emerald Expansion → FireRed, generation 3
- FireRed → Unbound, generation 4
- Unbound → Odyssey, generation 5
- Odyssey → H&S, generation 6
- H&S → Emerald Expansion, generation 7
- Emerald Expansion → Unbound, generation 8
- Unbound → Odyssey, generation 9

Each destination starts from its saved checkpoint with common party and
reviewed bag semantics; every captured native Flash image byte-compared
against a separately recomputed projection. All eight exact. Both Unbound
and Odyssey native RTC16 trailers remain exact on cold revisit. Original
ten fixture paths hashed before and after; unchanged. Native ordinary Save,
checkpoint, travel dialogue and cold Continue rather than simulated UI.

Nine original fictional H&S Pokémon identities, including exact original
native box records, retained. Two native Odyssey starter identities separately
preserved in raw native custody, visible as exact original 80-byte cards on
return. Native Unbound and Odyssey Switch operations persist after travel;
native FireRed Toss removes one common Potion exactly once; it stays absent
in all later compatible worlds. Native FireRed TM Case stays local. Local
H&S Whirlpool and Hoenn Dive are independent despite same raw ID 689.
Roost remains escrowed where unsupported. Odyssey Medica is not Potion.
Original H&S New Bark caught location/met level returns exactly; foreign
stock Trainer Memo cannot express that origin accurately everywhere.

Replay: tests/xgba_tardis_shared_five_world_native_replay.py receives binary,
five prepared ROM/save pairs and a fresh private output directory, ordered
H&S, EE, FR, UB, OD. It is source-only; no copyrighted donor or private
Flash, RTC, LCD or savestate is included.

Exact input pins (SHA256):
H&S ROM 2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5
H&S witness 3f13b4a100a7d90578e4ec0d9e208da4c951a1c9b9b06aff5caafe2a9c84a8ca
EE ROM ba239f1349cc4ae662aefa5d4340ac2d6b3a32945b9f988a27ece4559486723c
EE witness 58c3261e1d3e6299f963519e0f636086ec63f143914ef17ee420a26637a20907
FR ROM d2e795694f5a29b97b9b576735cc2ecf793d0759b1a4a97b4dda6cbd85e23935
FR arrival 38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487
UB ROM b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa
UB arrival 99c6039c4a88a082933ddbba9eb93bbb8f4820d564d919cd5fa2adfe43050180
OD ROM cf763fdf82055ff01fa78176fa2574e0eb3c3b919cef39e6d61da73fa096aad4
OD arrival 421e7cbf525e939b3e60873c120f9322e633aa6cf1f135971c2c06e873a6e32e

H&S fixture: prior native deposit plus diagnostic fictional roster and
machine seeds, native arrival; EE native intro/arrival plus diagnostic Dive
seed; FR native arrival before starter; UB native Shadow Base arrival;
OD native intro with actual two starters, disposable diagnostic opening
door, native Save/Continue in Talrega. Story progression after arrival,
every Pokémon/item/ability, captured Pokémon acquisition reconciliation,
global PC page UI, Radical Red, Ghost Grey and Android remain unverified.
Current UB projection uses 420 verified native slots; older two-box test
is a historical restricted revision, not the current expected projection.

Automated repeat:
PASS_NATIVE_FIVE_WORLD_CONTINUOUS_SHARED canonical9 local2 transfers8 generation9 direct_routes RTCx2 potion_toss regional_HM native_reorders exact
