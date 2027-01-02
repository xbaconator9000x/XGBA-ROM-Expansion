"""Host-only conserved semantic machine-bag reference; no native Flash writer.

Profiles are source-derived by xgba_tardis_machine_profiles.py. A machine is
identified by MOVE name and consumption policy, not TM/HM slot or raw item ID.
HMs are campaign-local progression items in this proof. TMs and a source-reviewed common consumable list are shared; unknown IDs
are refused, not guessed. The coordinator must
authenticate the active generation before using a projection or reconciling
native quantities; this module deliberately does not mount/save cartridges.
"""
from dataclasses import dataclass
from pathlib import Path
import argparse
import json
from hashlib import sha256

PROFILE_PATH = Path(__file__).resolve().parents[1] / "semantic-snapshots/curated/xgba_tardis_machine_profiles.json"
MAX_QTY = 65535  # Reference ledger, not a claim about native pocket capacity.
# Named, source-reviewed ordinary consumables. Their numerical effect follows
# the destination's native game (e.g. modern vs Gen III Super Potion HP).
MEDICINE = frozenset(("POTION","SUPER_POTION","HYPER_POTION","MAX_POTION",
                      "FULL_RESTORE","REVIVE","MAX_REVIVE","ANTIDOTE",
                      "PARALYZE_HEAL","AWAKENING","BURN_HEAL","ICE_HEAL",
                      "FULL_HEAL","ETHER","MAX_ETHER","ELIXIR","MAX_ELIXIR"))
BALLS = frozenset(("POKE_BALL","GREAT_BALL","ULTRA_BALL","MASTER_BALL"))
BERRIES = frozenset(name+"_BERRY" for name in "CHERI CHESTO PECHA RAWST ASPEAR LEPPA ORAN PERSIM LUM SITRUS".split())
REPELS = frozenset(("REPEL","SUPER_REPEL","MAX_REPEL"))
STONES = frozenset(("FIRE_STONE","WATER_STONE","THUNDER_STONE","LEAF_STONE","MOON_STONE","SUN_STONE"))
ORDINARY = REPELS | STONES
SHARED_ITEMS = frozenset("item:"+name for name in MEDICINE|BALLS|BERRIES|ORDINARY)


def refuse(message):
    raise ValueError(message)


def _qty(value):
    if type(value) is not int or not 1 <= value <= MAX_QTY:
        refuse("Invalid quantity")


def _entries(rows):
    """Exact, sorted immutable slot representation; reject duplicate IDs."""
    out = {}
    for item, qty in rows:
        if type(item) is not int or not 1 <= item <= 65535 or item in out:
            refuse("Invalid or duplicate native item ID")
        _qty(qty)
        out[item] = qty
    return tuple(sorted(out.items()))


@dataclass(frozen=True)
class Rule:
    item_id: int
    semantic: str
    policy: str
    local: bool = False

    @property
    def key(self):
        return self.semantic, self.policy


@dataclass(frozen=True)
class Profile:
    name: str
    pin: str
    rules: tuple[Rule, ...]

    def __post_init__(self):
        ids = set()
        shared = set()
        for rule in self.rules:
            if not isinstance(rule, Rule) or type(rule.item_id) is not int or not 1 <= rule.item_id <= 65535:
                refuse("Invalid source rule")
            if rule.item_id in ids:
                refuse("Ambiguous native item mapping")
            if rule.policy not in ("single-use", "reusable", "local"):
                refuse("Unknown consumption policy")
            if rule.policy == "local" and not rule.local:
                refuse("Local progression item cannot be shared")
            if not rule.local and rule.key in shared:
                refuse("Ambiguous shared move mapping")
            ids.add(rule.item_id)
            if not rule.local:
                shared.add(rule.key)

    @property
    def native(self):
        return {r.item_id: r for r in self.rules}

    @property
    def shared(self):
        return {r.key: r for r in self.rules if not r.local}


# R165 actual native original H&S 2.0.6 Save/cold witness conflicts with the
# source-derived pin for TM17 Protect. Do not assume the compiled policy of
# another TM or a modified runtime from this isolated result.
HNS_SOURCE_PIN = "167aa6d537b109bb229c231ddce4616974c4da71"
HNS_NATIVE_TM_CART = "cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191"
HNS_PROTECT_ITEM = 598

def load_profiles(path=PROFILE_PATH, *, native_hns_rom=None):
    """Load source-reviewed identities, applying the R165 policy exception.

    Until an actual mounted H&S cartridge is authenticated, Protect remains
    regional-local: neither legacy single-use nor reusable canonical stacks
    may be projected. Pass the exact original mounted ROM bytes (not a caller
    asserted hash); the observed reusable behavior is then enabled for this
    one item only. Modified builds require independent native review.
    """
    doc = json.loads(Path(path).read_text())
    if doc["schema"] != 1:
        refuse("Unsupported profile format")
    profiles = {name: Profile(name, d["pin"], tuple(Rule(*r) for r in d["rules"]))
                for name, d in doc["profiles"].items()}
    hns = profiles.get("johto")
    # A new source pin is not a native consumption-policy witness. Never
    # let an unreviewed Johto metadata file bypass the R165 exception.
    if hns is not None and hns.pin != HNS_SOURCE_PIN:
        refuse("Unreviewed H&S TM source pin")
    if native_hns_rom is not None:
        if (not isinstance(native_hns_rom, bytes) or len(native_hns_rom) != 0x2000000
                or sha256(native_hns_rom).hexdigest() != HNS_NATIVE_TM_CART
                or hns is None or hns.pin != HNS_SOURCE_PIN):
            refuse("Unreviewed H&S native TM runtime")
    if hns is not None:
        expect = Rule(HNS_PROTECT_ITEM, "tm:PROTECT", "single-use")
        if tuple(r for r in hns.rules if r.semantic == expect.semantic) != (expect,) or hns.native.get(HNS_PROTECT_ITEM) != expect:
            refuse("H&S TM17 source identity drift")
        policy = Rule(HNS_PROTECT_ITEM, expect.semantic,
                      "reusable" if native_hns_rom is not None else "local",
                      native_hns_rom is None)
        profiles["johto"] = Profile(hns.name, hns.pin,
                                    tuple(policy if r == expect else r for r in hns.rules))
    return profiles


def _ledger(rows):
    result = {}
    for semantic, policy, qty in rows:
        if not isinstance(semantic, str) or (not semantic.startswith("tm:") and semantic not in SHARED_ITEMS):
            refuse("Unknown shared semantic")
        if policy not in ("single-use", "reusable"):
            refuse("Unknown shared consumption policy")
        _qty(qty)
        key = semantic, policy
        if key in result:
            refuse("Duplicate canonical item")
        result[key] = qty
    return result


def _ledger_rows(ledger):
    return tuple((semantic, policy, qty) for (semantic, policy), qty in sorted(ledger.items()))


def decode(profile, slots):
    """Separate shared quantities from exact campaign-local native slots."""
    shared, local = {}, []
    for item, qty in _entries(slots):
        rule = profile.native.get(item)
        if rule is None:
            refuse(f"Unreviewed native item ID {item} in {profile.name}")
        if rule.local:
            local.append((item, qty))
        else:
            shared[rule.key] = qty
    return _ledger_rows(shared), tuple(local)


@dataclass(frozen=True)
class Projection:
    profile: Profile
    ledger: tuple
    local: tuple
    native: tuple
    escrow: tuple


def stage(profile, ledger, local=(), capacity=None):
    """Project a canonical bag without changing ownership or history.

    Unavailable or policy-incompatible TMs remain in canonical escrow.
    Never map an unavailable TM to an equally numbered but different move,
    and never project a consumable item as reusable (or vice versa).
    capacity, if supplied by a separately verified native adapter, limits
    total distinct slots; exceeding it refuses rather than truncates.
    """
    canonical = _ledger(ledger)
    local = _entries(local)
    if decode(profile, local)[0]:
        refuse("Shared entries in campaign-local inventory")
    visible, escrow = list(local), {}
    for key, qty in canonical.items():
        if key not in profile.shared:
            escrow[key] = qty
            continue
        visible.append((profile.shared[key].item_id, qty))
    native = _entries(visible)
    if capacity is not None and (type(capacity) is not int or capacity < len(native)):
        refuse("Native slot capacity exceeded")
    return Projection(profile, _ledger_rows(canonical), local, native, _ledger_rows(escrow))


def reconcile(projection, native_after):
    """Recover active shared/escrow ledger and local slots after native play.

    Accept a native save snapshot once only from the authenticated active
    generation. Escrow never becomes visible during this visit. Actual native
    consumptions, purchases, tosses and acquisitions are reflected by the
    native-after quantities; no artificial TM debit is done by the host.
    """
    expected = stage(projection.profile, projection.ledger, projection.local)
    if expected != projection:
        refuse("Inconsistent projection")
    visible, local = decode(projection.profile, native_after)
    a, b = _ledger(visible), _ledger(projection.escrow)
    if set(a) & set(b):
        refuse("Escrow/visible overlap")
    return _ledger_rows(a | b), local


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", choices=tuple(load_profiles()))
    p.add_argument("destination", choices=tuple(load_profiles()))
    p.add_argument("fixture", type=Path, help="JSON {source:[[ID,qty],...], destination_local:[[ID,qty],...]}")
    args = p.parse_args()
    profiles = load_profiles()
    fixture = json.loads(args.fixture.read_text())
    ledger, source_local = decode(profiles[args.source], fixture["source"])
    result = stage(profiles[args.destination], ledger, fixture.get("destination_local", []))
    print(json.dumps({"shared": ledger, "source_local": source_local, "destination_native": result.native,
                      "escrow": result.escrow, "native_save_written": False}, indent=2))


if __name__ == "__main__":
    main()

