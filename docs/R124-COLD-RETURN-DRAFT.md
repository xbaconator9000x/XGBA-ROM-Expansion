# R124: actual cold-loaded return witness

Actual native acceptance completed 29 December 2026 AEST, scoped only to the reviewed Ghost Grey / Radical Red pair. Not a release.

The exact R123 private owner was reproduced from authorized original donors, reviewed historic save packs, and the exact R105/R106 selector recipe. Its owner SHA-256 matched `6bae4f2d92c6ac8774d41d819a302c02cd2e3849e6683e7e3fb8e80d0a29c086`. This restoration is not a new milestone.

The initial native test revealed that Up8 only turned the cold-loaded player to face north. Ordinary Save correctly retained (20,15) and strict reboarding failed closed. The runner now submits a separate released Up press to walk one tile; no native core, saved-state, owner, or route guard changed.

Actual acceptance through pinned mGBA core fd9dc5c2cbf234365068855851107e762fc6211b:

- Independent native Continue from Radical Red off-portal (20,15), unchanged durable owner.
- Normal button movement and ordinary Save at (20,14), native bank 7, canonical generation 3. Frame 1282 receipt 983fc751a51839a5246410690666bf143b967e73264353bd9cc804e3a3b54ea5.
- Actual door reboarding, Future: Kanto menu selection, native travel in same host and automatic walk-out. Canonical generation 4 at frame 2211, receipt db4453d093de2e8095cf117e27cb3fe2c270c28c3ad79c1997043daa8a690bf7.
- Ordinary Ghost Grey Save at (25,15), native bank 6, canonical generation 5 at frame 3698. Receipt 2e8397becd4f1b4c0898129c76e2c4291db1ed2c0738c33c045eb4934b8a81ba.
- Separate cold Continue into the returned Ghost field, with exact unchanged durable owner, canonical collection and bag. The prior owner was unchanged, and every commit held the inactive peer Flash invariant.
- Two canonical Pokémon conserved and all shared/local bag records remained identical.

Private fixture inputs and native proof owner remain private. No game ROM, save, art, audio, or native screenshot is distributed here.

```sh
PYTHONPATH=tools python tools/xgba_resident_portal_accept.py PRIVATE_RECEIPTS SELECTOR_DIRECTORY NATIVE_CORE NEW_PRIVATE_R123 --save
PYTHONPATH=tools python tools/xgba_resident_portal_return_accept.py PRIVATE_RECEIPTS SELECTOR_DIRECTORY NATIVE_CORE NEW_PRIVATE_R123/owner.json NEW_PRIVATE_R124
```

Remaining: broadening the reviewed pair, general active-world and portal field coverage, Android integration, larger shared PC and item catalogue behavior, and seven-world integrated proof. This is not blanket game compatibility.
