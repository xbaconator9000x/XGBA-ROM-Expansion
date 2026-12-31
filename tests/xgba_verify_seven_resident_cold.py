"""Inspect the private R185 seven-resident witness against exact R182 records."""
from pathlib import Path
import argparse
import json
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_joined_guest_owner import flash
from xgba_paged_pc import stable, _unique
from xgba_seven_world_admission import BASE, RAM, PROFILES, admit, native_read, captured_bag
from xgba_shared_pc_ledger import digest, require

CLOSED_SHA = "713b7379d61dcfd028856983074be39d4af5220818f3677e75be2f4c47421321"
PRIMARY_SHA = "ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f"
OBSERVED_UB_SHA = "b105e96ea7e922cacecec95f7788180703797595061f7d2a37318e5b117902e3"
OBSERVED_HNS_AFTER_SHA = "373559d4a8f4040c492b42dc371ef5373d7b0fb96169a26ff4910594b9532e46"
UB_CLOCK_BYTES = (0x3b460, 0x3b461, 0x4539c, 0x45e8c, 0x45e8d, 0x45e8e, 0x45ea6, 0x45ea7, 0x45ea8)


def checked_payload(raw):
    doc = json.loads(raw, object_pairs_hook=_unique)
    require(set(doc) == {"payload", "sha256"} and digest(stable(doc["payload"])) == doc["sha256"],
            "owner receipt mismatch")
    return doc["payload"]


def aliases(world, donor, seed, image):
    cfg = PROFILES[world]
    generation, _, party, boxed, pc = native_read(cfg, donor, seed)
    addr = struct.unpack_from("<I", image, RAM + cfg.pc_ptr)[0] - BASE
    require(flash(image) == seed and image[cfg.party_count_ram] == len(party)
            and image[cfg.party_ram:cfg.party_ram + 100 * len(party)] == b"".join(party)
            and 0 <= addr <= RAM - len(pc) and image[addr:addr+len(pc)] == pc,
            "native party/PC/Flash alias violation")
    return generation, len(party), len(boxed), captured_bag(cfg, donor, seed)


def check(closed, rows, witness):
    require(digest(closed) == CLOSED_SHA and set(rows) == set(PROFILES),
            "exact closed registry and seven input tuples required")
    p = checked_payload(closed)
    original = bytes.fromhex(p["base_owner"])
    require(digest(original) == PRIMARY_SHA and p["mode"] == "closed-diagnostic-candidate" and
            p["canonical_generation"] == 79 and p["canonical_active"] == "heart-soul",
            "unexpected primary lineage")
    base = checked_payload(original)
    mirrors = dict(base["flashes"])
    mirrors.update({w: x["flash"] for w, x in p["new_worlds"].items()})
    require(set(mirrors) == set(rows), "mirror world set changed")
    for world, (donor, runtime, seed, historical) in rows.items():
        witness_image = (witness / f"{world}-cold.bin").read_bytes()
        require(bytes.fromhex(mirrors[world]) == seed, "registry Flash disagrees")
        admit(world, donor, runtime, seed, historical)
        if world == "unbound":
            # Time-dependent cold witness only; never weaken a paused transfer guard.
            require(digest(witness_image) == OBSERVED_UB_SHA and
                    tuple(i for i, (a, b) in enumerate(zip(witness_image, historical)) if a != b)
                    == UB_CLOCK_BYTES, "unexpected Unbound cold witness differences")
        else:
            require(witness_image == historical, "new simultaneous cold witness differs")
        g, party, boxed, _ = aliases(world, donor, seed, witness_image)
        print(f"PASS {world}: registry match, native Save {g}, party {party}, boxed {boxed}")
    after = (witness / "heart-soul-active-after.bin").read_bytes()
    require(digest(after) == OBSERVED_HNS_AFTER_SHA, "active H&S evidence differs")
    donor, _, seed, _ = rows["heart-soul"]
    aliases("heart-soul", donor, seed, after)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("closed", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("witness", type=Path)
    a = p.parse_args()
    rows = {w: tuple(Path(f).read_bytes() for f in names)
            for w, names in json.loads(a.manifest.read_bytes(), object_pairs_hook=_unique).items()}
    check(a.closed.read_bytes(), rows, a.witness)
