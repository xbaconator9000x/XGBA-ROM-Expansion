#!/usr/bin/env python3
"""Conservative, read-only source/ABI assessment of pret/pokefirered and CFRU.

The XGBA expansion adapter is validated only against RH-Hideout
pokeemerald-expansion. Nothing here infers compatibility from RHH, builds
anything, or touches the network. A status is "compatible" only when the
supplied upstream source is positively identified AND every static source
anchor the XGBA page/MMIO bridge requires is present. Unidentified or absent
sources are "unverified". Static source anchors never prove physical hardware
behaviour: the memory/hardware field is always unverified.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xgba_expansion_source_adapter as adapter

TARGETS = adapter.TARGETS
PAGE_BYTES = 0x4000
COMPATIBLE, INCOMPATIBLE, UNVERIFIED = "compatible", "incompatible", "unverified"

# (id, file, exact text the XGBA adapter anchors on, adaptation if missing)
ANCHORS = (
    ("agbmain_entry", "src/main.c", "void AgbMain(void)\n{",
     "Provide an AgbMain-equivalent boot site for the XGBA probe."),
    ("heap_init", "src/main.c", "    InitHeap(gHeap, HEAP_SIZE);",
     "Reserve the 16 KiB XGBA page out of the InitHeap range."),
    ("read_keys", "src/main.c", "    ReadKeys();",
     "Provide a per-frame main-loop hook for the XGBA provider."),
    ("map_layout_copy", "src/fieldmap.c",
     "    InitBackupMapLayoutData(mapLayout->map, mapLayout->width, mapLayout->height);",
     "Retarget the external map page hook to this engine's map-layout loader."),
    ("tileset_vram_copy", "src/fieldmap.c",
     "static void CopyTilesetToVram(struct Tileset const *tileset, u16 numTiles, u16 offset)",
     "Retarget the external tileset hook to this engine's tileset VRAM copy."),
    ("trainer_front_pic", "src/battle_gfx_sfx_util.c",
     "void DecompressTrainerFrontPic(enum TrainerPicID trainerPicId, enum BattlerId battler)",
     "Retarget the trainer sprite page hook to this engine's trainer pic loader."),
    ("pokemon_sprite_load", "src/battle_gfx_sfx_util.c", adapter.POKEMON_LOAD_SIGNATURE,
     "Retarget the Pokemon sprite page hook to this engine's battle sprite loader."),
    ("save_heap_lifecycle", "src/load_save.c", "InitHeap(gHeap, HEAP_SIZE);",
     "Keep the XGBA page excluded when save blocks relocate and the heap resets."),
)

CFRU_EXTRA = (
    "CFRU is a ROM-injection engine: the original game main loop and heap are "
    "not source-owned, so every hook needs a verified ROM offset (offsets.ini) "
    "and a free EWRAM region proven unused by the base ROM.",
)


def _read(root: Path, rel: str) -> str | None:
    path = root / rel
    try:
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None
    except OSError:
        return None


def identify(root: Path) -> str | None:
    """Return 'pret_pokefirered', 'cfru' or None. RHH expansion is never either."""
    if not root.is_dir():
        return None
    makefile = _read(root, "Makefile") or ""
    if ((root / "include/config/battle.h").exists()
            or "rh-hideout" in makefile.lower() or "leafgreen: all" in makefile):
        return None
    if (root / "include/global.h").is_file() and (root / "src/main.c").is_file() \
            and re.search(r"^FILE_NAME\s*:?=\s*pokefirered", makefile, re.M) \
            and "GAME_VERSION" in makefile:
        return "pret_pokefirered"
    if (root / "offsets.ini").is_file() and (root / "src").is_dir() \
            and any((root / n).is_file() for n in ("make.py", "linker.ld", "BPRE.ld")):
        return "cfru"
    return None


def _heap_checks(root: Path) -> tuple[list[dict], list[str]]:
    header = _read(root, "include/malloc.h") or ""
    match = re.search(r"#define\s+HEAP_SIZE\s+(0x[\da-fA-F]+|\d+)", header)
    size = int(match.group(1), 0) if match else None
    ok = size is not None and size > PAGE_BYTES and "gHeap[HEAP_SIZE]" in header
    evidence = {"id": "heap_capacity", "file": "include/malloc.h", "present": ok,
                "heap_size": size}
    return [evidence], ([] if ok else
                        ["Provide a source-owned EWRAM heap larger than the 16 KiB XGBA page."])


def assess_one(root: Path | None, expected: str, target: str) -> dict:
    result = _assess_one(root, expected, target)
    adaptations = list(result["required_abi_adaptations"])
    if result["status"] == UNVERIFIED:
        adaptations.append(f"Supply a positively identified {expected} source checkout "
                           "and re-run; no ABI compatibility is claimed without it.")
    elif result["status"] == COMPATIBLE:
        adaptations.append("Static anchors only: build the upstream source with the XGBA "
                           "hooks and pass the native emulation gates; physical hardware "
                           "remains unverified.")
    result["required_adaptations"] = adaptations
    return result


def _assess_one(root: Path | None, expected: str, target: str) -> dict:
    result = {"status": UNVERIFIED, "evidence": [], "required_abi_adaptations": [],
              "source_identified": False, "target": target,
              "built_from_upstream_source": False}
    if root is None:
        result["evidence"].append({"id": "source", "present": False,
                                   "detail": "no upstream source supplied; nothing assessed"})
        return result
    found = identify(root)
    if found != expected:
        result["evidence"].append({
            "id": "source_identity", "present": False,
            "detail": f"path is not recognised as {expected} (identified: {found})"})
        return result
    result["source_identified"] = True
    result["evidence"].append({"id": "source_identity", "present": True})
    missing: list[str] = []
    for ident, rel, text, fix in ANCHORS:
        body = _read(root, rel)
        count = body.count(text) if body is not None else 0
        result["evidence"].append({"id": ident, "file": rel, "present": count == 1,
                                   "occurrences": count})
        if count != 1:
            missing.append(fix)
    heap, heap_missing = _heap_checks(root)
    result["evidence"].extend(heap)
    missing.extend(heap_missing)
    if expected == "cfru" and missing:
        missing.extend(CFRU_EXTRA)
    result["required_abi_adaptations"] = missing
    result["status"] = INCOMPATIBLE if missing else COMPATIBLE
    return result


def assess(pret: Path | None, cfru: Path | None, target: str) -> dict:
    if target not in TARGETS:
        raise ValueError(f"unsupported game target: {target!r}")
    return {
        "target": target,
        "pret_pokefirered": assess_one(pret, "pret_pokefirered", target),
        "cfru": assess_one(cfru, "cfru", target),
        "scope": {
            "method": "static source anchors only; no build, no network",
            "rhh_expansion_is_not_evidence": True,
            "emulation_verified": False,
            "physical_hardware_verified": False,
            "physical_memory_note": "EWRAM page ownership and real-cartridge Flash/IRQ "
                                    "timing are unverified; emulated mGBA results do not "
                                    "establish physical hardware behaviour.",
        },
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True,
                   help="candidate upstream checkout (assessed against both engines)")
    p.add_argument("--target", choices=TARGETS, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(argv)
    source = args.source.resolve()
    report = assess(source, source, args.target)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
