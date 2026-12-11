"""Acceptance contract for the opt-in XGBA two-world gameplay fixture.

Call with observations from the native runner, never from guest-declared
PASS flags or an externally supplied report. The first six observations
in each mode come from one process; Continue is sampled in a fresh process.
The disabled session skips the NPC and return-flight checkpoints.
This module does not drive the fixture or emit the queue's proof field.
"""
from dataclasses import dataclass
import re

MapId = tuple[int, int]
DISABLED_PHASES = ("home", "refused", "cancelled", "saved", "continued")
PHASES = ("home", "outbound", "first_talk", "second_talk", "returned", "saved", "continued")


@dataclass(frozen=True)
class Observation:
    phase: str
    process: int
    frame: int
    map_id: MapId
    item_count: int
    story_flag: bool
    player_control: bool
    lcd_sha256: str
    actions: tuple[str, ...] = ()
    # Authenticated fetches DELTA since the previous checkpoint; no guest
    # provider counters accepted here.
    provider_reads: frozenset[str] = frozenset()
    outstanding_leases: int = 0
    # Independent authenticated reads recorded after the preflight closes.
    field_load_reads: frozenset[str] = frozenset()
    # Hash of the private Flash bytes after save / before cold boot.
    flash_sha256: str = ""


def _checksum(value: str) -> bool:
    return re.fullmatch(r"[a-f0-9]{64}", value) is not None and value != "0" * 64


def verify_round_trip(*, enabled: tuple[Observation, ...], disabled: tuple[Observation, ...],
                      home: MapId, destination: MapId, destination_pages: frozenset[str]) -> dict:
    if home == destination or not destination_pages:
        raise AssertionError("A distinct destination and authenticated map pages are required")
    if any(len(m) != 2 or any(type(n) is not int or not 0 <= n <= 255 for n in m)
           for m in (home, destination)):
        raise AssertionError("Invalid fixture map IDs")
    for name, observations in (("enabled", enabled), ("disabled", disabled)):
        if tuple(o.phase for o in observations) != (PHASES if name == "enabled" else DISABLED_PHASES):
            raise AssertionError(f"{name}: missing or out-of-order native checkpoints")
        start, *route, saved, continued = observations
        if (len({o.process for o in observations[:-1]}) != 1
                or continued.process == start.process):
            raise AssertionError(f"{name}: Continue did not launch a fresh process")
        if (any(o.frame < 0 for o in observations)
                or any(a.frame >= b.frame for a, b in zip(observations[:-2], observations[1:-1]))):
            raise AssertionError(f"{name}: native frame sequence is not strictly increasing")
        if any((o.phase != "refused" and not o.player_control)
               or (o.phase == "refused" and o.player_control)
               or not _checksum(o.lcd_sha256) for o in observations):
            raise AssertionError(f"{name}: no live LCD or player control at checkpoint")
        if any(o.outstanding_leases != 0 for o in observations):
            raise AssertionError(f"{name}: outstanding native lease")
        if any(type(o.item_count) is not int or o.item_count < 0 or type(o.story_flag) is not bool
               for o in observations):
            raise AssertionError(f"{name}: invalid item or story flag witness")
        if start.item_count or start.story_flag:
            raise AssertionError(f"{name}: reward present before the first interaction")
        if any(o.map_id != home for o in (start, saved, continued)):
            raise AssertionError(f"{name}: did not start, save and Continue on original home map")
        if "save_menu_confirm" not in saved.actions or "title_continue_confirm" not in continued.actions:
            raise AssertionError(f"{name}: missing measured save or Continue input")
        if not _checksum(saved.flash_sha256) or saved.flash_sha256 != continued.flash_sha256:
            raise AssertionError(f"{name}: missing or different Flash backing the cold boot")
        if name == "enabled":
            outbound, first, second, returned = route
            if returned.map_id != home:
                raise AssertionError("Native Fly did not return to original home map")
            if ("fly_menu_confirm" not in outbound.actions
                    or "a_button_interact" not in first.actions
                    or "a_button_interact" not in second.actions
                    or "fly_menu_confirm" not in returned.actions):
                raise AssertionError("enabled: missing measured game-menu or A-button inputs")
            if any(o.map_id != destination for o in (outbound, first, second)):
                raise AssertionError("Native Fly did not reach the authored destination")
            if not destination_pages.issubset(outbound.field_load_reads & outbound.provider_reads):
                raise AssertionError("Fly arrival lacks authenticated destination page fetches")
            if outbound.lcd_sha256 == start.lcd_sha256:
                raise AssertionError("Fly arrival reuses home LCD evidence")
            if outbound.item_count or outbound.story_flag:
                raise AssertionError("Reward granted before pressing A at the destination")
            if any(o.item_count != 1 or not o.story_flag for o in observations[2:]):
                raise AssertionError("First reward, duplicate rejection or cold persistence failed")
        else:
            refused, cancelled = route
            if (not {"fly_map_attempt", "fly_map_refused"}.issubset(refused.actions)
                    or "fly_menu_cancel" not in cancelled.actions
                    or any({"fly_menu_confirm", "a_button_interact"}.intersection(o.actions)
                           for o in observations)):
                raise AssertionError("Provider-disabled run lacks a refused Fly attempt and native cancellation")
            if any(o.map_id != home or o.item_count or o.story_flag or o.provider_reads
                   or o.field_load_reads for o in observations):
                raise AssertionError("Provider-disabled run left home or saw external reads or rewards")
    return {"home_map": list(home), "destination_map": list(destination),
            "destination_page_count": len(destination_pages),
            "reward_count_after_continue": enabled[-1].item_count}
