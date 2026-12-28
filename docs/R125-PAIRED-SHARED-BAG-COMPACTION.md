# R125: exhausted shared stack no longer strands the reviewed resident pair

Source-only checkpoint after the actual R124 Ghost Grey / Radical Red
return witness. No donor-game replay, new release or wider cartridge
admission is claimed.

## Root cause

R124's durable owner correctly reconciles ordinary native Saves. If the
player spends the last shared Poké Ball in one world, however, the
inactive world's old native pocket still contains a stale physical stack.
When that stack is followed by a region-local item, deleting it while
preserving every row's physical index produces a hole. Both legacy native
bag codecs refused that candidate. This is a valid state transition, not
lost canonical ownership.

The paused joint owner now opts in to a **deterministic compact projection**:
existing shared IDs keep their slots while present; newly visible shared
IDs occupy the first vacant slot in native-ID order; only remaining holes
are compacted. Surviving local rows retain exact IDs, quantities and
relative order; they do not change world or pocket. Ghost's local ball
ID 2 is not RR's shared Ultra Ball. Key items, HMs/TMs and berries are
not moved and their separate regional custody is unchanged. Ordinary
medicines that were not already source-reviewed remain local, and
unsupported shared semantics remain escrow.

An independent production C header reconstructs the same result from the
fully mirrored native before/after pocket arrays. It refuses rewritten
local IDs/quantities/order, duplicated IDs, zero-count occupied rows,
holes, unreviewed pockets, invalid shared quantity and arbitrary changes
outside the native allowed byte mask. Ghost live/save encryption and
active-bank checksum checks, RR extended sector layout and footers, and
all party/PC and unrelated memory checks remain unchanged. The caller
still must hold the original frozen pair, exact reviewed native route,
complete readback and one-use durable CAS. No new guest request, profile,
item rule, owner schema or registry fingerprint is introduced. Legacy
standalone/native projection deliberately retains its old refusal;
the 1,600-byte bag-delta cap is unchanged.

## Evidence

Original native-layout fixtures with actual Python codecs and independently
compiled production C header exercised both paired directions: normal
Save to zero shared balls, then stale destination with two local rows,
compaction and one owner publication. The inactive source Flash and both
Pokémon remain exact. Coherent Flash+RAM+CRC alterations to local quantities,
order, duplicates and invalid shared quantities are refused. Stale owner
CAS, partial target RAM failure and pre-rename publication failure keep
both previous native mirrors and the previous owner. A guest-request-shaped
portal fixture also exercises the production C portal guard, destination
cache, one-use acknowledgement and replay refusal. RR's reviewed ordinary
item pocket is tested directly with a regional medicine following Potion;
this is not a claim that Potion is newly portable into Ghost.

```sh
PYTHONPATH=tools:tests python -m unittest \
  test_xgba_resident_pc_compaction \
  test_xgba_resident_pc_bag_owner \
  test_xgba_resident_pc_joint_guard \
  test_xgba_resident_pc_portal \
  test_xgba_resident_pc_field_save \
  test_regional_bag -v
```

This is a fixture-backed repair to a shared-system blocker, not native
gameplay evidence for the new case. R124's actual owner checkpoint is
unchanged and remains the native acceptance starting point. A later
private native acceptance should acquire/spend the final shared ball
through normal gameplay while an actual local ball follows it in the
inactive world's pocket, then witness real portal transfer, normal Save,
and independent cold Continue. The full mGBA/JNI/Android rebuild is
outstanding; no game ROMs, save data, screenshots, art or music are
distributed in this source checkpoint.
