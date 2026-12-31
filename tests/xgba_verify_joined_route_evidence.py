"""Verify private R184 pilot evidence; no game bytes or saves are bundled."""
from pathlib import Path
import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_joined_route_owner import _aliases, _read, _review_native, configure, digest, flash, require

ROUTE = ("firered", "emerald", "unbound", "odyssey")
CORE_FILES = ("firered", "emerald", "unbound", "odyssey")
SHORT = ("fr", "ee", "ub", "od")


def verify(read, donors, runtimes):
    configure(runtimes)
    prior = _read(read("owner-start.receipt"))
    for leg, (src, dst) in enumerate(zip(ROUTE, ROUTE[1:]), 1):
        owner = _read(read(f"owner-{leg}-next.receipt"))
        require(owner["visited"] == list(ROUTE[:leg + 1]) and owner["active"] == dst
                and owner["generation"] == prior["generation"] + 1, "owner lineage drift")
        require(all(owner[k] == prior[k] for k in
                    ("prior_owner", "canonical", "uid", "local", "shared", "revision",
                     "heart_soul_flash", "heart_soul_keys")), "unreviewed change in canonical or escrow")
        frozen = read(f"{dst}-{leg}-frozen.bin")
        staged = read(f"{dst}-{leg}-staged.bin")
        arrival = read(f"{dst}-{leg}-arrival.bin")
        request = read(f"{src}-{leg}-request.bin")
        departure = read(f"{src}-{leg}-departure.bin")
        dormant = read(f"{src}-{leg}-dormant.bin")
        require(digest(frozen) == prior["frozen"][dst] and
                flash(frozen).hex() == prior["flashes"][dst], "frozen destination differs")
        require(flash(staged) == flash(arrival) == bytes.fromhex(owner["flashes"][dst]) and
                flash(departure) == flash(request) == bytes.fromhex(owner["flashes"][src]) and
                departure == dormant, "source freeze or accepted destination mirror differs")
        card = bytes.fromhex(owner["canonical"])
        native = _review_native(dst, donors[dst], flash(arrival), card, owner["local"][dst])
        _aliases(dst, donors[dst], arrival, native)
        saved = read(f"{SHORT[leg]}-{leg}-saved.bin")
        cold = read(f"{SHORT[leg]}-{leg}-cold.bin")
        require(flash(saved) == flash(cold), "ordinary saved Flash changed at cold")
        for sample in (saved, cold):
            n = _review_native(dst, donors[dst], flash(sample), card, owner["local"][dst])
            require(n[0] > native[0] and n[2:5] == native[2:5], "Save/cold native party/PC/bag drift")
            _aliases(dst, donors[dst], sample, n)
        print(f"PASS {src} -> {dst}; owner generation {owner['generation']}, "
              f"ordinary native save {native[0]} -> {n[0]}, exact cold RAM aliases + Flash")
        prior = owner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", action="append", required=True, type=Path)
    for world in CORE_FILES:
        parser.add_argument(f"--{world}-donor", required=True, type=Path)
        parser.add_argument(f"--{world}-runtime", required=True, type=Path)
    args = parser.parse_args()

    def read(name):
        for d in args.evidence:
            match = d / name
            if match.is_file():
                return match.read_bytes()
        raise FileNotFoundError(name)

    def named(category):
        return {world: getattr(args, f"{world}_{category}").read_bytes() for world in CORE_FILES}

    verify(read, named("donor"), named("runtime"))


if __name__ == "__main__":
    main()
