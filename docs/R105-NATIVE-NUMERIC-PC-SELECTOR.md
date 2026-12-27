# R105: scalable numeric native RR shared PC chooser

Base fd54f1d0e9c21dc47751781941259e8d35dc86c2. Exact scoped RR candidate
dbc70098167bf7eff8ee8d784fafa49a8a43ecca42c5691bedace4cca1d2a2cd.
`xgba_rr_shared_pc_numeric.build_numeric` creates exact SHA-256
05f36bcaa317cd32ec8eba5294f45ae000400a717ab690466999a9a858c06a1a.

At the reviewed Viridian PC tile, native **Shared boxes** offers Jump to
box, Next box, Previous box, Box 1000 and Cancel. Jump asks for three
decimal digits, with two reusable six-row menus (0–4 + More, 5–9 + Back);
001–999 are encoded one-based, and Box 1000 has a separate entry. No static
list of hundreds of boxes. Ordinary D-pad/A and a native yes/no
confirmation issue a token. B or No cancels. The host reads the token
only after a reviewed selector observation, complete closed-field witness
and unchanged canonical owner/Flash hashes. Canonical capacity is the
authority, not the native number. Zero, exceeding capacity, previous from
first and next from last all fail closed. Invalid requests return a host
error; player-facing invalid-range feedback is still a production TODO.

The native physical first-box title is a projection of the logical page:
only nine bytes at reviewed RR storage offset 0x8344 and checksum of that
storage sector are permitted to differ in addition to the standard R101
row projection. Exact neighbour anchors protect adjacent names. The
original physical box layout remains unchanged. Actual title reads Box37,
Box111 and Box112, not a global replacement of text "Box1". Native rename
or unreviewed old cache label causes a fail-closed page transition.

One exact native session: arbitrary jump 037 → 111 → Next 112 →
Previous 111, reopen real storage after each request; empty, Rowlet,
empty, Rowlet. Actual native PC withdrawal, unsaved page switch refused,
ordinary native Save generation 8, exact canonical recovery with two party
owners and no duplicate. Initial logical population scoped from two
previously verified owned records; Rowlet relocated to logical slot 3301
for test setup. Actual native guard run separately exercised B-cancel,
one-shot replay refusal and out-of-range Previous at Box1, Box1000 on
120-box store, and 000. 1000 legal numerical values covered by focused
unit test. All audio callbacks silent; no protected ROM, save, screenshot
or audio distributed.

Scope: RR Viridian PC-facing native script and isolated host acceptance
only; no production coordinator linkage, universal PC hook, native live
visual updates while menu is open, or release. Physical window remains
30 native slots, each page is a distinct logical cache backed by canonical
ownership.

Separate minimal cold acceptance: jump to Box111, actual withdraw, ordinary
Save generation 8, fresh core Continue, exact Flash unchanged, whole native
PC storage RAM matches saved storage, two native party and canonical owners,
logical Box111 title visibly retained in empty native storage. This is a
separate cold test from the uninterrupted four-page run. Eight selector
and 12 existing paging tests passed (20 focused total).
