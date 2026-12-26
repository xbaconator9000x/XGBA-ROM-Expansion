# Local shared saved-checkpoint coordinator
This experimental native mGBA mode is distinct from the original volatile
independent-cartridge resume mode. The actual authenticated guest route is
consumed before staging ownership. A caller must use the game's native Save
and then the headless `checkpoint` command. Only Flash that matches that
saved checkpoint is used; unsaved RAM, location or progress is not migrated.
At route time the existing mGBA core clones the active native Flash, freezes
its state, invokes the exact-layout H&S/EE bridge, and mounts a fresh cold
native destination core with a projected snapshot. Only after that mount
succeeds is the canonical owner advanced. The destination does not resume a
stale native cache. If validation fails, the route is sealed and no next
owner is published. Original local input ROM and Flash files are untouched.

The sidecar owns 70 boxes / 2,100 slots, of which page zero (14 boxes / 420
slots) is projected into the native game's PC at present. All other pages
remain conserved in the sidecar; a native page-switch control is not yet
implemented. Johto and Hoenn use independent story and local pockets.
Reviewed Potion and move-keyed consumable TM identities from the two
verified native pocket fields transfer; incompatible TMs remain in escrow.
Raw HM IDs and unknown items remain local to the verified region/pocket.
Other pockets stay unchanged in each world's own Flash. The current profile
supports only the previously reviewed starter records and New Bark origins;
foreign met-location is shown honestly in Hoenn and restored on return.
Any new species, acquisition/release or unsupported held-item/record
metadata is refused, not dropped.

Use `xgba-tardis-coordinator --shared-saved manifest.tsv heart-soul
tools/xgba_tardis_shared_transition.py` with exact reviewed H&S and EE
prepared ROM and private fixture Flash paths. Both fixtures must match the
coordinator's strict preflight profile. Use native Save, then checkpoint,
before triggering the guest phonebox. The mode is local-only, session state
and generated Flash copies ephemeral. No general ROM, Android, complete
gameplay, unsaved-state or recovery capability is claimed.

The host transaction regression checks nine unique fictional native-record
identities, native move order and a PC slot move, exact source provenance,
hidden page conservation, shared Potion and TM consumption, distinct
regional HM IDs, Roost escrow, unchanged story sentinel, stale route and
ownership refusal. This is a **synthetic layout regression**, not a native
gameplay acceptance test. Actual native replay must be recorded separately.

Actual native acceptance: an exact recovered prepared Johto/clean Hoenn pair
ran real guest phonebox routes H&S→EE→H&S in one modified mGBA coordinator.
A previously real native H&S PC deposit produced a 5-party/4-box roster (nine
unique test identities). The roster was used on a clean exact native New Bark
arrival (diagnostic preparation; not a Violet story transfer). H&S performed
native Save generation2→3 and checkpoint. Hoenn received five party Pokémon
and one Potion, confirmed native Toss and saved generation1→2. Native guest
return committed canonical owner Johto generation3. Fresh cold Continue
rendered all five native party Pokémon and empty native Bag; exact party and
box bytes and original location provenance returned. Projected/returned
native Flash matched independent bridge recomputation byte-for-byte.
The original input native saves/ROMs were left unchanged.
The original ARM diagnostic guest also passed authenticated shared transfer
and return, with uncheckpointed route refusal.
