# R81 reviewed Ghost Rowlet native party bridge

Source-only follow-on to R69/R78/R79, based on
`32d2cd7a436fbd6de93e9a70a8f684c1fd80309a`.

The adapter maps Ghost Grey Rowlet, Startle, Growl and Scrappy by origin,
not by numerical equality. RR slot 252 uses move slots 821/829 and regular
second ability 83; H&S slot 1524 uses 935/45 and native ability 113;
FR slot 440 uses 355/45 and native ability 78. The unrelated native species
and moves remain unaffected. Runtime Flash methods require the exact
previously bound ROM digest; stock donor ROMs are not bound runtimes.

The origin record is escrowed. A verified per-title native template retains
title-specific display ball, met-location marker, and unused PP encoding;
those values never replace the original catch provenance. A card is matched
by both PID and OT, not party position. On the known level-5 medium-slow
interval, XP above the threshold maps without rounding (Ghost/H&S/FR 135,
RR 134; exact next threshold 179). RR's unrepresentable final extra point,
unsupported level, unbound move, item, held-item or catch/identity change,
missing or duplicate card, and mismatched cartridge refuse rather than
coercing the record. H&S's HP-debt cache is recomputed.

Three pinned private ordinary Save receipts pass readback (R69 RR generation
4, R78 H&S generation 6, R79 FR generation 3). H&S's battle damage 13/19
and depleted Startle PP 34 survive projection into both other formats;
FR's own native PP 34 also reconciles. Nine source/destination combinations
return the exact canonical record. Controlled codec-only changes cover
nonzero IV, EV, XP progress, stats, current HP and consumed PP. This is a
receipt replay, not a newly captured gameplay session. The private input
ZIPs are not part of this checkpoint.

Run the private replay with owner-supplied receipts:
```sh
PYTHONPATH=tools python -B tests/xgba_foreign_rowlet_bridge_receipts.py \
  XGBA-R69-private-proof.zip XGBA-R78-private-HNS-Rowlet.zip \
  XGBA-R79-private-FR-Scrappy.zip
```

The module doesn't change a shared session or publish a save. It can stage a
replacement of an already bound, unique native party card and return the
verified candidate Flash bytes. A caller still needs the exact reviewed
runtime for each world, a transaction covering its live party aliases, and
combined state supervision. Not implemented here: native insertion into an
empty destination, level-six or evolving Rowlet, new/reordered moves, boxed
encoding, other species, or any of the four unbound worlds. A continuous
H&S-player TARDIS capture is not proven by this replay.

