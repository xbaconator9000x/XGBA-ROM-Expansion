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

## Actual private native acceptance, 29 December 2026

The exact R124 owner receipt remained unchanged. The actual original donors
and R124 selector carts were authenticated. The pinned mGBA desktop shared
library was rebuilt incrementally (changed coordinator C and relink; no core
rebuild). A separate synthetic test owner stages only one actual Ghost-native
local Ghost Ball row ×2 immediately after its existing Poke Ball ×10. The
exact Ghost Ball donor row hash is pinned, the four native row bytes and
active checksum are the only permitted changes, and all other native,
canonical and regional records are conserved. This initial local ball is
**not** a claim of an actual in-game pickup.

| Actual event | Canonical generation | Owner receipt SHA256 |
|---|---:|---|
| Separate stage from R124 | 5 | `c22c63aa695aab82b23f230275fa92967a4e1953a6a32f3a0c65f86168b3dc73` |
| Ordinary Ghost Save at Pallet (25,14), native bank 7, frame 804 | 6 | `17f7cd88f962426ec7e78d8e7cd2a8c7b74a0fcd4289564e68dc117983f1d96c` |
| Actual GG→RR native transfer, frame 2325 | 7 | `449602908d9cf2640a0cce96b8e7c0bb89466ef33e11a6380f5f98bafd72059a` |
| Actual native RR Bag Toss ×10, ordinary Save (20,14), native bank 8, frame 5229 | 8 | `49fb6e5f1bda55bbb08da117d62c9c6ee35b72d99f3f0e3273cec0ddbc2d843c` |
| After independent cold Continue, actual RR→GG native compacting transfer, frame 509 | 9 | `a7717857312c2eb71d7fe099b1d18ed6973f358a3a897cbaf976e6cd1d71e16f` |
| Ordinary Ghost Save at (25,15), native bank 8, frame 2539 | 10 | `f2b8d163bed33c86c12a2112a6d1036409c8ffdf101b83e1d0d2a77af057525a` |

The first hop and second hop each used actual native TARDIS request,
released input, full resident destination stage, fade, black-midpoint
activation and automatic walk-out; no boot/reset/input injection during
either individual hop. In the first session, the RR native Bag presented
10 Poké Balls, actual quantity selection wrapped to 10, confirmed Toss
of all 10, and the resulting Poké Balls pocket was empty. The ordinary
Save reconciled the canonical shared stack to zero and left the inactive
Ghost Flash exactly unchanged: shared Poké Ball ×10 followed by Ghost
Ball ×2, plus the regional key ×1.

**A distinct second-hop bug was observed:** the first attempt to immediately
return from RR within the same original resident host refused at the
native portal route gate before frozen owner staging, sealed the route,
and made no native writes. The verified gen8 owner was retained. No
continuous two-hop claim is made for this round. A separate cold Continue
of that exact gen8 owner physically boarded both native endpoints and
the second hop accepted the real R125 compaction. Native Ghost Bag
displayed only Ghost Ball ×2, now in the first physical row. Ordinary
Save and an independent cold Continue showed the same native pocket,
with the final owner receipt byte-identical and no new receipt. Two
canonical Pokémon, the Ghost-local key, and the inactive RR Flash
(`26284a3d597271a9f7398b3f65f97a9da81e8f6811aed71b4d6db630c76a40de`)
were conserved.

The exact staged source helper is verified to reproduce the synthetic
gen5 receipt. The new opt-in runner transcribes the actual native button
sequence and assertions; the interactive native run above is the actual
evidence, not a second invocation of the newly consolidated runner.

```sh
PYTHONPATH=tools python tools/xgba_resident_compaction_accept.py \
  PRIVATE_RECEIPTS SELECTOR_DIRECTORY NATIVE_CORE EXACT_PRIVATE_R124_OWNER NEW_PRIVATE_OUTPUT
```

The original R124, exhausted gen8 and final gen10 synthetic private owners
are independently retained; no ROM/save/screenshots or other game assets
are published here. Continuous paired multi-hop admission is a separate
next fix, not a reason to weaken compaction or custody checks.
