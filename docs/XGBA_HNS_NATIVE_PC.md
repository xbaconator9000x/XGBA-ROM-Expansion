# R79: native Heart & Soul PC geometry, custody and exact local cycle

Opt-in adapter for exact original H&S 2.0.6 and its already reviewed R78
Ghost Rowlet candidate. The general PC ledger now describes per-world party
count width/offset, party offset, and complete storage size. Other profiles
retain their established defaults. H&S has 420 80-byte records, full 34,144
byte storage (400 extra fusion bytes, which must be empty), one-byte count
at SB1+0x238, party at +0x23c, globals 020342a4/02034764 and dynamic
SB1/PC pointers at 030041d8/030041dc. All 14 Flash sector checksums and
generations are validated; wrong source, nonzero fusion data, unknown
party slots and overlapping live alias ranges refuse.

Actual native R78 normal gen6 source: H&S protagonist Gold, imported Ghost
Rowlet and ordinary H&S Cyndaquil. The native controller walked Route29,
fled encounters, completed the native Cherrygrove guide, then entered the
Pokémon Center and walked up to the PC. Ordinary Save generation7. Actual
PC menu deposited Cyndaquil into Box1 slot1 and ordinary Saved gen8;
independent cold Continue found the boxed Cyndaquil, native PC withdrew it,
normal Saved gen9; a further cold Continue retained both exact 100-byte
party records. No emulator memory writes or fixture Pokémon were used.
Each Save's Flash image was unchanged 240 frames later. Complete 34,144-byte
PC payload restored, unrelated Rowlet exact. Stored and live global party
aliases and complete storage compare against ordinary Save. Cold gen8
global inactive tail cleared four known header scratch bytes; the exact
observation verifier recognizes that only, while strict live-write planner
continues refusing every mismatch. Ordinary Save synchronizes the previously
stale SB1 party mirror after the PC UI has returned to the field.

The origin-qualified Cyndaquil native 80-byte box record projects to the
stock FireRed native representation using the existing reviewed species,
move and met-location conversion; exact reverse preserves all origin bytes.
This is a per-card static conversion, **not** a native FireRed trip or a claim
that the unbound Ghost Rowlet can enter stock FireRed. The generic ledger now
accepts same-world native checkpoint relocations without claiming acquisition
or release. A full native travel plan still requires independently reviewed
bindings for every card and peer.

Private receipt archive includes actual native saves, EWRAM dumps, selected
native LCD frames and input logs, no ROMs or music. Reconstruct the R78-H&S
candidate per its exact existing source recipe and set XGBA_R79_ROM to that
private local ROM; XGBA_R79_RECEIPTS points to the unpacked directory. Run
`python -m unittest discover -s tests -p 'test_xgba_shared_pc*.py'`.
