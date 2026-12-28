# R119 — native shared-owner joint projection guard

R118 provided one canonical PC/party/bag owner and a private paired
PC-context handoff. The original C coordinator only had the separately
reviewed PC-page and legacy (non-paged) TARDIS byte guards. The new
production desktop ABI `xgba_resident_pc_joint_projection` independently
validates a whole destination snapshot before either native peer may be
written. The private `MultiOwner.travel_joint` transaction can execute
this optional guard under the same owner lock, after composing and
validating the candidate and before any native write or durable CAS.

The validator accepts only the two existing reviewed storage geometries:
same active Flash bank, section IDs/order/generation/checksums, full
native party and PC RAM/Flash mirrors, complete bag pocket mirrors
(including the Ghost native-vs-save encryption key), disjoint alias
ranges, native field callbacks, zero selector token, and byte-exact
unrelated EWRAM/IWRAM/Flash/LCD preservation. RR's extended items/balls
are reconstructed from the three active bank tails plus fixed extra
sectors, with untouched sector footers. GG permits only its native ball
pocket. Local keys/TMs/berries and unsupported rows cannot be changed
under the new guard. The trusted Python owner remains responsible for
all canonical Pokémon identities/revisions, item ownership and semantic
custody, source snapshot, admission, and recoverable publication.

The actual pinned/patched mGBA shared library builds, exports this ABI
and was loaded and called through ctypes on both actual R118
owner-generated fictional native-layout transfer candidates. The
independent header unit and the production library return identical
decisions. Wrong profiles, malformed geometry, unrelated RAM/Flash,
alias tampering, a coherent CRC plus local-key mutation and a validator
refusal under the owner lock were refused. No peer writes or owner
publication occur on refusal. 17 affected tests passed, including
existing joint rollback/single owner tests because this changed their
transaction boundary.

This is the native destination projection preflight needed for a future
paused guest portal handoff. It **does not** enable the legacy route,
admit an unreviewed selector/cart, publish itself, stage live native
portal memory or resume a core. Positive native gameplay remains
unverified for the simultaneous selector/portal cartridges; exact
portal witness and guest-request latch, guarded stage/ack and native
boarded walk-out are the next gate. No donor game, save or footage is
included in this checkpoint. Android unchanged.
