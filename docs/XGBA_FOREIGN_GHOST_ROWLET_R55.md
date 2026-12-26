# R55: source-authentic Ghost Grey Rowlet sidecar resources

The same integer species/move/ability identifiers can have different native
meanings in different ROMs. This source-only extractor uses the exact
owner-provided Ghost Grey 1.0.5 donor to package **Ghost Grey Rowlet**, not
FireRed Bulbasaur. A destination-identity-bound XGBA resource manifest stores
the names, raw species stats, front/back sprite pages, normal/shiny palettes,
both current move records (Startle and Growl), both source ability names
(Overgrow and Scrappy), and a canonical origin namespace. All 13 resources
are placed beyond 32 MiB; the existing sidecar reader verifies each complete
resource in bounded 256-byte chunks. The sprite and palette pointers are
checked against the pinned original native registries; no music is touched.
A private visual inspection confirmed the actual two monochrome sprites.

Run locally with the exact private owner donor:
`python tools/xgba_foreign_ghost_rowlet_pages.py GHOST_ROM firered-r51 NEW_PRIVATE_DIRECTORY`.
The exact test donor is passed via `XGBA_GHOST_GREY_DONOR`. Do not commit or
publish the private generated pack or original donor.

Actual source typing is Grass/Ghost, stat order HP/Atk/Def/Speed/SpAtk/SpDef
45/49/49/45/65/65. Startle is a Ghost move with power40, accuracy95, PP35;
its numeric effect is an origin-native field, not a FireRed-compatible proof.
No raw original ID is allocated in a foreign destination. The prior RHH
battle sprite bridge supports only a fixed allowlist and validates its own
same-species source data. To actually battle using this foreign Rowlet, a
destination must reserve an independent foreign species/move/ability namespace,
validate and load sidecar metadata/graphics into that slot, execute the reviewed
destination-native mechanics and preserve original save identity and roundtrip.
That adapter is not implemented here. No Radical Red donor was available and
neither Radical Red nor FireRed gameplay with this Rowlet is claimed.

## Subsequent native stock FireRed diagnostic

A separate **disposable** stock-FR diagnostic now reads authenticated sidecar
resources on the host and projects the bytes into an isolated cartridge copy
before mounting. This is not a live guest mailbox page fetch and not a normal
campaign ROM or compatible save. It reserves the original unused old-Unown
placeholder species252, new move355, relocates original tables with all old
rows intact, and copies the origin-accurate graphics, profile, name and Startle
record from the sidecar. No native Tackle or Bulbasaur is overwritten. The
native move animation is aliased to vanilla Tackle as a presentation
substitution. Stock FireRed lacks Scrappy, so ability is explicitly disabled for
the isolated proof only; neither diagnostic save nor card can be roundtripped.

Actual muted native FireRed summary shows origin monochrome front sprite,
Rowlet Lv5, Grass/Ghost, OT, source ID, HP19/19; native moves screen shows
distinct Ghost Startle PP35/35 and normal Growl 40/40. Native ability shows
"No special ability"; that is an acknowledged limitation, not Scrappy proof.
Exact temporary ROM hash `1e00ca8b1c10702dd82f0e5abb855677bbcb175e69c54a795e243485c4a77c85`,
exact diagnostic Flash `15a40c97a8743552fe85f29eb5130bd3809bd0133df4c2702a87450f3a72de94`.
No original source ROM, graphics, saves or temporary target distributed.
