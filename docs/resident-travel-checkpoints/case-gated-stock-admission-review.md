# Case-gated stock admission (source-only review)

Parent: `09c3a5fb09db8985d04dad6dc9ce7fe7bfd07a8e`. This checkpoint follows the independent
legacy Odyssey projection and H&S Protect source-pin guards.

The newer general FireRed and Odyssey codecs had a separate read/admission
gap. They rejected *desired* reviewed machine projection without a local
TM Case, but their input-side canonical inventory capture admitted
inconsistent decoded stock. On the ordinary pure source regression,
the old FireRed read boundary accepted Protect without a local TM Case;
the old Odyssey capture accepted reviewed Giga Drain or local TM40 without
a case, or accepted reviewed reusable quantity two. Five expected-refusal
assertions failed against the previous code, without a real cartridge or
player save. This demonstrates the source boundary defect, not that a
player acquired such stock during the verified native routes.

One shared decoded-pocket guard now admits only already-owned exact local
case quantity one for explicitly reviewed case-gated machine rows. For
Odyssey, reviewed reusable stocks (including the reviewed local TM40) must
also have quantity one. The existing FireRed consumable Protect quantity
and identity are retained. FireRed applies the guard before deriving
canonical shared/local inventory; Odyssey applies it at canonical capture
and the direct writer boundary before any write candidate is produced.
The raw diagnostic reader remains available for inspecting an inconsistent
input without legitimising its stock. This does not provision a key,
convert a TM, repair a malformed player save, or classify unknown local
rows. Existing seven-native escrow and exact donor/layout guards are
unchanged.

## Source-only regression results

29/29 ordinary Python unittest groups passed using exact public source
modules and the three candidate files in an in-memory read-only loader.
Tests use tiny synthetic decoded pocket arrays; the isolated FireRed
canonical boundary check supplies a ten-byte synthetic pocket buffer and a
mocked prior PC/codec receipt. Odyssey tests mock only the already-decoded
read result so the canonical admission/direct writer invariant is actually
exercised. Refusal occurs before candidate geometry is called. No native
cart, emulator, private save, source fixture, physical device, or protected
asset is used. The prior 25 source tests are included unchanged.

From a normal checkout, rerun the 25 tests listed by the two preceding
source reviews and:

```sh
PYTHONPATH=tools:tests python3 -B -m unittest -v test_xgba_native_case_stock_admission
```

The four new tests cover missing/malformed local case, the actual FireRed
read boundary, Odyssey canonical capture and early direct-writer rejection,
and unchanged valid/unknown local inventory plus the Unbound control.
The exact R199 and later owner-native receipts are not rerun or changed;
this is a source-side guard, not a new native gameplay certification.
