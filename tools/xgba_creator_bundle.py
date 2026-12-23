"""Read-only consistency check for an automatic-spill creator bundle."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import stat

from xgba_expansion_map_pages import PAGE, WINDOW
from xgba_resource_sidecar import (_read_manifest, _validate_identity, FORMAT, VERSION,
                                   MAX_CHUNK_SIZE, MAX_RESOURCES, SHA256)

SOURCE_ID = "rhh-emerald-expansion-1.17.2"
GRID_ID = re.compile(r"rhh\.m\.[0-9a-f]{4}\.00")
CEDAR_MAP = "MAP_XGBA_CEDAR_ROOM"
GALLERY_MAP = "MAP_XGBA_GALLERY_0000"
LAB_MAP = "MAP_LITTLEROOT_TOWN_PROFESSOR_BIRCHS_LAB"
LAB_SLOT = 58
SECONDARY_MAPS = frozenset((CEDAR_MAP, GALLERY_MAP, LAB_MAP))
CREATOR_ROOM = re.compile(r"MAP_XGBA_[A-Z][A-Z0-9_]{0,39}")
MAX_SECONDARY_ROOMS = 2
SECONDARY_BYTES = 500 * 32
SECONDARY_ID = re.compile(r"rhh\.s\.[0-9a-f]{4}\.00")
MAP_ID = re.compile(r"MAP_[A-Z0-9_]+")


@dataclass(frozen=True)
class BundleCheck:
    rom_bytes: int
    external_bytes: int
    grid_count: int
    secondary_bytes: int
    secondary_rooms: tuple[str, ...]
    external_rooms: tuple[str, ...]
    rom_sha256: str
    entries: tuple[tuple[int, int, int, bytes], ...]


    @property
    def secondary_room(self):
        return ", ".join(self.secondary_rooms) or None


def _file(bundle, name):
    path = bundle / name
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError as exc:
        raise ValueError(f"{name} is missing. Keep all files from the same build together.") from exc
    if not stat.S_ISREG(mode):
        raise ValueError(f"{name} must be a regular file in the bundle folder.")
    return path


def _read_digest(handle, length, label):
    digest = hashlib.sha256()
    remaining = length
    while remaining:
        block = handle.read(min(remaining, MAX_CHUNK_SIZE))
        if not block:
            raise ValueError(f"{label} is truncated. Recopy it from the same build.")
        digest.update(block)
        remaining -= len(block)
    return digest.hexdigest()


def verify_bundle(bundle):
    root = Path(bundle).resolve()
    manifest = _read_manifest(_file(root, "creator-grid.json"))
    if (not isinstance(manifest, dict)
            or set(manifest) != {"format", "version", "source_identity", "data_file", "resources"}
            or manifest["format"] != FORMAT or type(manifest["version"]) is not int
            or manifest["version"] != VERSION or manifest["data_file"] != "creator-grid.bin"):
        raise ValueError("creator-grid.json is not a supported XGBA creator manifest.")
    identity = _validate_identity(manifest["source_identity"], "bundle source identity")
    if identity.id != SOURCE_ID:
        raise ValueError("creator-grid.json is not for the supported Emerald creator bundle.")
    rom = _file(root, "creator.gba")
    data = _file(root, "creator-grid.bin")
    rom_bytes = rom.stat().st_size
    if not 0 < rom_bytes <= WINDOW:
        raise ValueError("creator.gba does not fit the 32 MiB cartridge window.")
    with rom.open("rb") as handle:
        if _read_digest(handle, rom_bytes, "creator.gba") != identity.sha256 or handle.read(1):
            raise ValueError("creator.gba does not match creator-grid.json. Use files from the same build.")

    resources = manifest["resources"]
    if not isinstance(resources, list) or len(resources) > MAX_RESOURCES:
        raise ValueError("creator-grid.json has an invalid resource list.")
    ids = set()
    rooms = {}
    cursor = 0
    secondary_slots = {}
    entries = []
    extra_secondary = 0
    size = data.stat().st_size
    with data.open("rb") as handle:
        for index, row in enumerate(resources, start=1):
            if not isinstance(row, dict) or set(row) != {"id", "offset", "logical_offset", "length", "sha256", "map_id"}:
                raise ValueError(f"Invalid resource record #{index} in creator-grid.json.")
            resource, length, digest, room = (row[k] for k in ("id", "length", "sha256", "map_id"))
            secondary = isinstance(resource, str) and SECONDARY_ID.fullmatch(resource) is not None
            grid = isinstance(resource, str) and GRID_ID.fullmatch(resource) is not None
            reviewed_secondary = isinstance(room, str) and room in SECONDARY_MAPS
            creator_secondary = (isinstance(room, str) and not reviewed_secondary
                                 and CREATOR_ROOM.fullmatch(room) is not None)
            if (not (grid or secondary) or resource in ids
                    or not isinstance(digest, str) or not SHA256.fullmatch(digest)
                    or type(length) is not int or not 0 < length <= PAGE
                    or type(row["offset"]) is not int or row["offset"] != cursor
                    or type(row["logical_offset"]) is not int or row["logical_offset"] != WINDOW + cursor
                    or (secondary and ((not reviewed_secondary and not creator_secondary)
                                       or length != SECONDARY_BYTES or room in secondary_slots
                                       or len(secondary_slots) >= MAX_SECONDARY_ROOMS
                                       or (creator_secondary and extra_secondary)))
                    or (grid and room is not None and (not isinstance(room, str) or not MAP_ID.fullmatch(room) or room in rooms))):
                raise ValueError(f"Invalid or duplicate resource record #{index} in creator-grid.json.")
            slot = int(resource[6:10], 16)
            ids.add(resource)
            if secondary:
                if room == LAB_MAP and slot != LAB_SLOT:
                    raise ValueError("Shared Lab tiles need their pinned layout ID.")
                if slot == 0:
                    raise ValueError("External secondary tiles need a nonzero layout ID.")
                secondary_slots[room] = slot
                extra_secondary += int(creator_secondary)
            elif room is not None:
                rooms[room] = slot
            if cursor + length > size:
                raise ValueError(f"creator-grid.bin is truncated at {room or resource}. Recopy it from the same build.")
            if _read_digest(handle, length, "creator-grid.bin") != digest:
                raise ValueError(f"creator-grid.bin differs at {room or resource}. Recopy it from the same build.")
            entries.append((int(secondary), slot, length, bytes.fromhex(digest)))
            cursor += length
        if cursor != size or handle.read(1):
            raise ValueError("creator-grid.bin contains unlisted bytes. Use files from the same build.")
    if LAB_MAP in secondary_slots and len(secondary_slots) != 1:
        raise ValueError("Shared Lab and individual room art cannot be mixed.")
    grid_by_slot = {slot: room for room, slot in rooms.items()}
    if any((room in rooms and slot != rooms[room])
           or (slot in grid_by_slot and grid_by_slot[slot] != room)
           for room, slot in secondary_slots.items()):
        raise ValueError("The external grid and tiles must address the same layout.")
    return BundleCheck(rom_bytes, cursor, len(resources) - len(secondary_slots),
                       SECONDARY_BYTES * len(secondary_slots),
                       tuple(secondary_slots), tuple(rooms), identity.sha256, tuple(entries))
