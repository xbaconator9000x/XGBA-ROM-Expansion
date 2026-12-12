"""Host reference for XGBA campaign switching; no ROM data or engine hooks."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import hmac
import json
import os
from pathlib import Path
import tempfile

ARRIVAL = {
    "rocket": "rocket:arrival",
    "hoenn": "hoenn:littleroot",
    "johto": "johto:new-bark",
    "firered": "firered:pallet",
}
ORDER = tuple(ARRIVAL)
DESTINATIONS = {key: (town, key + ":second-town") for key, town in ARRIVAL.items()}


class Refused(ValueError):
    pass


def new_save():
    states = {key: {"visited": [], "flags": [], "badges": [], "quest_items": {}}
              for key in ORDER}
    states["rocket"]["visited"] = [ARRIVAL["rocket"]]
    return {
        "version": 1, "active": "rocket", "location": ARRIVAL["rocket"],
        "campaigns": states,
        "player": {"party": [], "boxes": [], "bag": {}, "money": 0, "caught": []},
    }


def page(campaign, direction):
    if campaign not in ORDER or direction not in (-1, 1):
        raise Refused("invalid campaign or map direction")
    return ORDER[(ORDER.index(campaign) + direction) % len(ORDER)]


def fly_options(save, campaign):
    if campaign not in ORDER:
        raise Refused("unknown campaign")
    visited = save["campaigns"][campaign]["visited"]
    return tuple(town for town in DESTINATIONS[campaign] if town in visited) or (ARRIVAL[campaign],)


def fly(save, campaign, town):
    if town not in fly_options(save, campaign):
        raise Refused("destination not visited")
    updated = deepcopy(save)
    updated["active"] = campaign
    updated["location"] = town
    visit(updated, town)
    return updated


def visit(save, town):
    active = save["active"]
    if town not in DESTINATIONS[active]:
        raise Refused("town is outside active campaign")
    visited = save["campaigns"][active]["visited"]
    if town not in visited:
        visited.append(town)
    save["location"] = town


def receive(save, specimen, *, starter=False):
    """The adapter must use canonical specimen/species IDs, not raw donor IDs."""
    player = save["player"]
    local = save["campaigns"][save["active"]]
    if starter and "starter" in local["flags"]:
        raise Refused("starter already received in this campaign")
    if any(mon["id"] == specimen["id"] for mon in player["party"] + player["boxes"]):
        raise Refused("specimen already present")
    if not specimen["id"] or not specimen["species"]:
        raise Refused("missing specimen identity")
    (player["party"] if len(player["party"]) < 6 else player["boxes"]).append(deepcopy(specimen))
    if specimen["species"] not in player["caught"]:
        player["caught"].append(specimen["species"])
    if starter:
        local["flags"].append("starter")


def _bytes(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def load(path):
    try:
        envelope = json.loads(Path(path).read_bytes())
        save = envelope["payload"]
        checksum = hashlib.sha256(_bytes(save)).hexdigest()
        if not hmac.compare_digest(envelope["sha256"], checksum):
            raise Refused("save checksum mismatch")
        if type(save["version"]) is not int or save["version"] != 1:
            raise Refused("unsupported save version")
        active = save["active"]
        if active not in ORDER or set(save["campaigns"]) != set(ORDER):
            raise Refused("invalid campaign namespace")
        if save["location"] not in DESTINATIONS[active] or save["location"] not in save["campaigns"][active]["visited"]:
            raise Refused("invalid saved destination")
        return save
    except (ValueError, KeyError, TypeError, UnicodeError) as error:
        if isinstance(error, Refused):
            raise
        raise Refused("malformed save") from error


def commit(path, save, *, before_replace=None):
    """Atomic host replacement; not a GBA Flash implementation."""
    path = Path(path)
    payload = _bytes(save)
    envelope = _bytes({"payload": save, "sha256": hashlib.sha256(payload).hexdigest()})
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + ".")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(envelope)
            stream.flush()
            os.fsync(stream.fileno())
        if before_replace is not None:
            before_replace()
        os.replace(temp, path)
        parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    finally:
        Path(temp).unlink(missing_ok=True)


def transfer(path, save, campaign, town, *, preflight, before_replace=None):
    """Publish the new campaign only after destination preflight and save commit."""
    updated = fly(save, campaign, town)
    if not preflight(campaign, town):
        raise Refused("destination unavailable")
    commit(path, updated, before_replace=before_replace)
    return updated
