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
