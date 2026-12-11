#!/usr/bin/env python3
"""Native patched-mGBA acceptance for source-built RHH expansion variants.

Requires a separate upstream RHH checkout BUILT by the reversible source
adapter and an intact pinned mGBA Git checkout. The guest, not the host,
initiates the MMIO request. Never uploads ROMs, extracted art or saves.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "integration/mgba"),
               str(ROOT / "tests")]

import xgba_expansion_source_adapter as adapter
import xgba_expansion_map_pages as map_pages
import xgba_expansion_trainer_pages as trainer_pages
import xgba_expansion_pokemon_pages as pokemon_pages
import xgba_resource_integration_smoke as r6
import xgba_resource_sidecar as sidecar
import xgba_mgba_run as launcher
import xgba_expansion_flash_acceptance as flash
import apply_core_patch
import test_xgba_r7_mgba_core as r7

RESOURCE_OFFSET = r6.RESOURCE_OFFSET
PAGE_PAYLOAD = bytes(((i * 7 + 47) % 256 for i in range(16 * 1024)))
RESOURCE_SIZE = len(PAGE_PAYLOAD)


def verify_elf_probe(source: Path, target: str, trainer_battle: bool = False) -> tuple[Path, int]:
    rom = source / f"poke{target}.gba"
    elf = source / f"poke{target}.elf"
    if not rom.is_file() or not elf.is_file():
        raise AssertionError("RHH expanded game native ARM output absent")
    if not 0 < rom.stat().st_size <= 32 * 1024 * 1024:
        raise AssertionError("RHH expanded ROM exceeds native cartridge window")
    symbols = r7.run(["arm-none-eabi-nm", "-g", elf]).stdout
    matches = re.findall(
        r"^([0-9a-fA-F]{8})\s+[A-Za-z]\s+gXgbaExpansionProof$",
        symbols, re.MULTILINE)
    if len(matches) != 1:
        raise AssertionError("RHH actual game EWRAM proof symbol missing")
    if trainer_battle and not re.search(
            r"^[0-9a-fA-F]{8}\s+[Tt]\s+XgbaExpansionTrainerBattleTick$",
            symbols, re.MULTILINE):
        raise AssertionError("RHH ROM was not built with --trainer-battle")
    address = int(matches[0], 16)
    if not 0x02000000 <= address <= 0x02040000 - (540 if trainer_battle else 28):
        raise AssertionError("RHH source-built EWRAM proof outside 256 KiB")
    return rom, address


def provider_digest(entries) -> str:
    """Order-independent digest of provider (id, length, sha256) identity."""
    rows = sorted((e["id"], int(e["length"]), e["sha256"]) for e in entries)
    if len({r[0] for r in rows}) != len(rows):
        raise AssertionError("Provider manifest has duplicate resource ids")
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def rebuild_provider_entries(source: Path, target: str, scratch: Path,
                             layouts: list, png: str) -> list:
    entries = []
    for layout in layouts:
        plan = map_pages.build(source, target, layout, scratch / "maps", primary_png=png)
        entries += [{"id": n, "length": e.length, "sha256": e.sha256}
                    for n, e in sidecar.load_manifest(plan["private_manifest"]).resources.items()]
    for build, sub in ((trainer_pages.build, "trainers"), (pokemon_pages.build, "pokemon")):
        seen = {x["id"] for x in entries}
        entries += [{"id": n, "length": e.length, "sha256": e.sha256}
                    for n, e in sidecar.load_manifest(build(source, target, scratch / sub)).resources.items()
                    if n not in seen]
    return entries


def verify_integrated_session(*, flash_results: dict, cache_tokens: dict,
                              churn_tokens: dict, page_entries: list,
                              rebuilt_digest: str, source_clean_after: bool,
                              published: list) -> dict:
    """Fail closed unless every accumulated native stage agrees across modes."""
    modes = {"enabled", "disabled"}
    if set(flash_results) != modes or set(cache_tokens) != modes or set(churn_tokens) != modes:
        raise AssertionError("Integrated session lacks enabled and disabled runs")
    if provider_digest(page_entries) != rebuilt_digest:
        raise AssertionError("Provider manifests are not deterministic across rebuilds")
    if not source_clean_after:
        raise AssertionError("Original source was not restored after the integrated session")
    if published:
        raise AssertionError("Integrated session published ROM, save or asset data: "
                             + ", ".join(sorted(published)))
    on, off = flash_results["enabled"], flash_results["disabled"]
    for run in (on, off):
        if (not run["cold_layout"] or run["cold_layout"] != run["write_layout"]
                or run["cold_map"] != run["write_map"]
                or run["cold_party_fingerprint"] != run["write_party_fingerprint"]
                or run["cold_field_flags"] != run["write_field_flags"]):
            raise AssertionError("Original map IDs or saved state were not retained across cold Continue")
    # Independent battle runs may legitimately save different flags or party
    # progress; each mode is pinned to its own save, but map IDs must match.
    if on["cold_layout"] != off["cold_layout"] or on["cold_map"] != off["cold_map"]:
        raise AssertionError("Original map IDs differ between provider and fallback modes")
    prefix = f"rhh.m.{on['cold_layout']:04x}."
    if not any(name.startswith(prefix) for name in on["cold_provider_reads"]):
        raise AssertionError("Cold continue did not read the retained original map from the provider")
    if (cache_tokens["enabled"]["town_hash"] != cache_tokens["disabled"]["town_hash"]
            or churn_tokens["enabled"]["route_hash"] != churn_tokens["disabled"]["route_hash"]):
        raise AssertionError("Original map grids differ between provider and fallback")
    return {"layout": on["cold_layout"], "map": on["cold_map"],
            "provider_digest": rebuilt_digest}


ROCKET_FLY_WITNESSES = (
    "gXgbaRocketFlyMenuFrames", "gXgbaRocketFlyCursorSection", "gXgbaRocketCampMenuAttempts",
    "gXgbaRocketCampMenuRefusals", "gXgbaFlyMenuConfirms", "gXgbaFlyWarpDispatches",
    "gXgbaRocketFlyMenuCancels", "gXgbaRocketFieldState",
    "gXgbaRocketRewardBranches", "gXgbaRocketDuplicateBranches", "gXgbaRocketTravelStage",
    "gXgbaRocketFlyEffectDetail", "gXgbaRocketReloadObject", "gXgbaRocketReloadPointer",
    "gObjectEventPic_RocketM", "gXgbaRocketSaveCursor", "gXgbaRocketSaveConfirms",
    "gXgbaRocketSaveWrites", "gXgbaRocketContinueMenu", "gXgbaRocketContinueSelected",
    "gXgbaRocketFieldLayout", "gPlttBufferUnfaded", "gPlttBufferFaded",
)


def rocket_fly_addresses(symbols: str) -> tuple[int, ...]:
    addresses = []
    for name in ROCKET_FLY_WITNESSES:
        match = re.findall(rf"^([0-9a-fA-F]{{8}})\s+[A-Za-z]\s+{name}$", symbols, re.MULTILINE)
        if len(match) != 1:
            raise AssertionError(f"Rocket Fly requires one native ELF symbol {name}")
        addr = int(match[0], 16)
        if not 0x02000000 <= addr <= 0x0203fffc or addr & 3 or addr in addresses:
            raise AssertionError(f"Rocket Fly witness {name} does not have distinct aligned EWRAM")
        addresses.append(addr)
    return tuple(addresses)


def prove(source: Path, mgba: Path, target: str, output: Path, *,
          map_smoke: bool = False, overworld_play: bool = False,
          trainer_battle: bool = False, flash_probe: bool = False,
          rocket_fixture: bool = False, rocket_fly_leg: bool = False) -> dict:
    if rocket_fly_leg and (not rocket_fixture or not overworld_play or target != "emerald"):
        raise ValueError("The Rocket Fly first-leg test currently requires an Emerald fixture")
    if rocket_fixture and not overworld_play:
        raise ValueError("Rocket Camp boot smoke requires native overworld play")
    if flash_probe and not trainer_battle:
        raise ValueError("RHH Flash requires the trainer battle fixture")
    # The trainer battle fixture always carries the original-save witness, so
    # every accumulated native run ends with a private Flash cold restart.
    flash_probe = flash_probe or trainer_battle
    if map_smoke and overworld_play:
        raise ValueError("Overworld play and isolated map smoke cannot run together")
    if trainer_battle and (map_smoke or overworld_play):
        raise ValueError("Trainer battle acceptance is exclusive of map and overworld modes")
    if target not in adapter.TARGETS:
        raise ValueError("Unrecognized expanded game variant")
    source = source.resolve()
    mgba = mgba.resolve()
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    upstream_sha = adapter.require_release_tag(source, adapter.VALIDATED_RELEASE)
    if upstream_sha != adapter.VALIDATED_RELEASE_SHA:
        raise AssertionError("Upstream source release identity drift")
    if r7.run(["git", "-C", source, "status", "--porcelain"]).stdout.strip():
        raise AssertionError("Source adapter left the upstream repository dirty")
    rom, proof_address = verify_elf_probe(source, target, trainer_battle)
    fly_addresses = rocket_fly_addresses(r7.run(
        ["arm-none-eabi-nm", "-g", rom.with_suffix(".elf")]).stdout) if rocket_fly_leg else ()
    flash_address = 0
    if flash_probe:
        symbols = r7.run(["arm-none-eabi-nm", "-g", rom.with_suffix(".elf")]).stdout
        matches = re.findall(r"^([0-9a-fA-F]{8})\s+[A-Za-z]\s+gXgbaExpansionFlashProof$",
                             symbols, re.MULTILINE)
        if len(matches) != 1:
            raise AssertionError("Build with --trainer-battle (which includes the Flash witness)")
        flash_address = int(matches[0], 16)
        if not 0x02000000 <= flash_address <= 0x0203FFC0 or flash_address & 3:
            raise AssertionError("RHH Flash proof must be an aligned 64-byte EWRAM witness")
    game_bytes = rom.read_bytes()
    game_sha = hashlib.sha256(game_bytes).hexdigest()
    if PAGE_PAYLOAD in game_bytes:
        raise AssertionError("External resource must not be embedded in the ROM")

    mgba_sha = r7.run(["git", "-C", mgba, "rev-parse", "HEAD"]).stdout.strip()
    if mgba_sha != adapter.MGBA_PIN:
        raise AssertionError("Native mGBA source is not the pinned version")
    apply_core_patch.apply(mgba)
    build = Path(tempfile.mkdtemp(prefix="xgba-rhh-mgba-", dir=output))
    r7.run(["cmake", "-S", ROOT / "integration/mgba", "-B", build,
            "-DCMAKE_BUILD_TYPE=Release",
            "-DXGBA_MGBA_CHECKOUT=" + str(mgba)], timeout=240)
    r7.run(["cmake", "--build", build, "--target",
            "xgba-mgba-headless", "--parallel", "2"], timeout=1300)
    executable = build / "xgba-mgba-headless"
    if not executable.is_file():
        raise AssertionError("Real patched native mGBA build missing")

    resource_id = f"expansion.{target}.bridge"
    external = output / "xgba-private-test-sidecar.bin"
    with external.open("wb") as file:
        file.truncate(RESOURCE_OFFSET + RESOURCE_SIZE)
        file.seek(RESOURCE_OFFSET)
        file.write(PAGE_PAYLOAD)
    page_entries = []
    if map_smoke or overworld_play or trainer_battle:
        first = ("LAYOUT_LITTLEROOT_TOWN" if target == "emerald"
                 else "LAYOUT_PALLET_TOWN")
        layouts = ([first, "LAYOUT_ROUTE101" if target == "emerald" else "LAYOUT_ROUTE1"]
                   if overworld_play or trainer_battle else [first])
        png = ("data/tilesets/primary/general/tiles.png" if target == "emerald"
               else "data/tilesets/primary/general_frlg/tiles.png")
        with external.open("r+b") as combined:
            combined.seek(0, 2)
            for layout in layouts:
                plan = map_pages.build(source, target, layout,
                                       output / "private-source", primary_png=png)
                page_manifest = sidecar.load_manifest(plan["private_manifest"])
                for name, entry in page_manifest.resources.items():
                    if not re.fullmatch(r"rhh\.[mps]\.[0-9a-f]{4}\.[0-9a-f]{2}", name):
                        raise AssertionError("Unexpected RHH original external resource")
                    with page_manifest.data_path.open("rb") as original:
                        original.seek(entry.offset)
                        blob = original.read(entry.length)
                    if hashlib.sha256(blob).hexdigest() != entry.sha256:
                        raise AssertionError("Original RHH source page SHA-256 mismatch")
                    offset = combined.tell()
                    combined.write(blob)
                    page_entries.append({"id": name, "offset": offset,
                                         "length": entry.length,
                                         "sha256": entry.sha256})
    if rocket_fixture:
        from xgba_expansion_rocket_fixture import (append_emerald_fixture_tilesets,
                                                    append_private_page, append_rocket_sprite, overlay)
        symbols = r7.run(["arm-none-eabi-nm", "-g", rom.with_suffix(".elf")]).stdout
        if not any(line.endswith(" gXgbaRocketCampMenuAttempts") for line in symbols.splitlines()):
            raise AssertionError("ROM not built with the Rocket Camp Fly route")
        with overlay(source, target) as camp:
            if camp.page in game_bytes:
                raise AssertionError("Authored Rocket Camp page must come from the sidecar")
            page_entries.append(append_private_page(external, camp, page_entries))
            if rocket_fly_leg:
                page_entries.extend(append_emerald_fixture_tilesets(source, external, camp, page_entries))
                page_entries.append(append_rocket_sprite(source, external, page_entries, game_bytes))
    # Supply authentic trainer pages for both native field-loader and playable
    # navigation acceptance. They remain separate from the original map pages;
    # the host provider can serve both through the existing 16-KiB lease.
    if map_smoke or overworld_play or trainer_battle:
        trainer_manifest = sidecar.load_manifest(trainer_pages.build(
            source, target, output / "private-source" / "trainers"))
        seen = {entry["id"] for entry in page_entries}
        with external.open("ab") as combined:
            for name, entry in trainer_manifest.resources.items():
                if name in seen or not re.fullmatch(r"rhh\.trainer\.[0-9a-f]{4}", name):
                    raise AssertionError("Unexpected or duplicate trainer resource")
                with trainer_manifest.data_path.open("rb") as original:
                    original.seek(entry.offset)
                    blob = original.read(entry.length)
                if len(blob) != 2048 or hashlib.sha256(blob).hexdigest() != entry.sha256:
                    raise AssertionError("Original trainer page integrity mismatch")
                offset = combined.tell()
                combined.write(blob)
                page_entries.append({"id": name, "offset": offset,
                                     "length": len(blob), "sha256": entry.sha256})
                seen.add(name)
    # Original Pokemon battle sprite pages (opponent front, player back).
    if trainer_battle:
        pokemon_manifest = sidecar.load_manifest(pokemon_pages.build(
            source, target, output / "private-source" / "pokemon"))
        seen = {entry["id"] for entry in page_entries}
        expected_sizes = {"f": 4096, "b": 2048}
        with external.open("ab") as combined:
            for name, entry in pokemon_manifest.resources.items():
                if name in seen or not re.fullmatch(r"rhh\.mon\.[fb]\.[0-9a-f]{4}", name):
                    raise AssertionError("Unexpected or duplicate Pokemon resource")
                with pokemon_manifest.data_path.open("rb") as original:
                    original.seek(entry.offset)
                    blob = original.read(entry.length)
                if (len(blob) != expected_sizes[name[8]]
                        or hashlib.sha256(blob).hexdigest() != entry.sha256):
                    raise AssertionError("Original Pokemon page integrity mismatch")
                offset = combined.tell()
                combined.write(blob)
                page_entries.append({"id": name, "offset": offset,
                                     "length": len(blob), "sha256": entry.sha256})
                seen.add(name)
        if {e["id"] for e in page_entries if e["id"].startswith("rhh.mon.")} != {
                "rhh.mon.f.0001", "rhh.mon.f.004a", "rhh.mon.b.0001", "rhh.mon.b.004a"}:
            raise AssertionError("Pokemon provider pages do not match the verified species")
    manifest = output / "xgba-private-test-manifest.json"
    manifest.write_text(json.dumps({
        "format": sidecar.FORMAT,
        "version": sidecar.VERSION,
        "source_identity": {"id": f"rhh-{target}-expansion-1.17.2",
                            "sha256": game_sha},
        "data_file": external.name,
        "resources": [{"id": resource_id,
                       "offset": RESOURCE_OFFSET,
                       "length": RESOURCE_SIZE,
                       "sha256": hashlib.sha256(PAGE_PAYLOAD).hexdigest()}] + page_entries,
    }), encoding="utf-8")

    outputs = {}
    pokemon_tokens = {}
    lifecycle_tokens = {}
    pressure_tokens = {}
    churn_tokens = {}
    cache_tokens = {}
    lifecycle_quiescent = {}
    flash_results = {}
    rocket_fly_results = {}
    rocket_return = ""
    for enabled in (True, False):
        def launch_phase(phase=None, private_save=None, *, fly=False, rocket_flash=None, rocket_continue=False):
            return launcher.launch(
                rom, manifest, resource_id, emulator=executable,
                frames=3600 if trainer_battle else 1200, probe_address=proof_address,
                expansion_dir=output, expansion_target=target,
                expansion_overworld=overworld_play,
                expansion_rocket=fly_addresses if fly else (),
                rocket_flash=rocket_flash, rocket_continue=rocket_continue,
                expansion_trainer_battle=trainer_battle,
                expansion_flash_phase=phase,
                expansion_flash_save=private_save,
                expansion_flash_probe=flash_address,
                disabled=not enabled,
                extra_resource_ids=tuple(entry["id"] for entry in page_entries))

        if flash_probe:
            log, observed_flash = flash.prove_phases(launch_phase, build, enabled=enabled)
            flash_results["enabled" if enabled else "disabled"] = observed_flash
        else:
            log = launch_phase().stdout
        label = "enabled" if enabled else "disabled"
        if rocket_fly_leg:
            try:
                if enabled:
                    rocket_flash = output / "private-rocket-native.sav"
                    try:
                        rocket_flash.write_bytes(b"\xff" * 0x20000)
                        fly_log = launch_phase(fly=True, rocket_flash=rocket_flash).stdout
                        saved = rocket_flash.read_bytes()
                        if (len(saved) != 0x20000 or saved == b"\xff" * 0x20000
                                or "PASS_XGBA_ROCKET_NATIVE_SAVE" not in fly_log):
                            raise AssertionError("Native save screen did not write exact-sized Flash")
                        cold = launch_phase(fly=True, rocket_flash=rocket_flash, rocket_continue=True).stdout
                        if "PASS_XGBA_ROCKET_COLD_CONTINUE target=emerald stardust=1 story_flag=1 home_layout=10" not in cold:
                            raise AssertionError("Fresh emulator Continue did not prove home, item and flag")
                        if rocket_flash.read_bytes() != saved:
                            raise AssertionError("Read-only Continue unexpectedly rewrote Flash")
                        print(next(x for x in cold.splitlines() if x.startswith("PASS_XGBA_ROCKET_COLD_CONTINUE")), flush=True)
                    finally:
                        rocket_flash.unlink(missing_ok=True)
                else:
                    fly_log = launch_phase(fly=True).stdout
            except RuntimeError as error:
                # Thumb's visible PC is ahead of the faulting instruction.
                # Resolve the instruction and call site against this same ELF.
                locations = set(re.findall(
                    r"Rocket render fault: pc=([0-9a-f]{8}) lr=([0-9a-f]{8}) thumb=([01])",
                    str(error)))
                for pc, lr, thumb in sorted(locations):
                    points = [max(0, int(pc,16) - (4 if thumb == "1" else 8)),
                              max(0, (int(lr,16) & ~1) - 2)]
                    sources = r7.run(["arm-none-eabi-addr2line", "-f", "-e", rom.with_suffix(".elf"),
                                      *(hex(x) for x in points)]).stdout.strip().replace("\n"," | ")
                    print(f"RHH Rocket symbolized render fault pc={pc} lr={lr}: {sources}", flush=True)
                raise
            marker = f"PASS_XGBA_ROCKET_FLY_FIRST_LEG target=emerald enabled={int(enabled)} "
            line = next((line for line in fly_log.splitlines() if line.startswith(marker)), "")
            if not line:
                raise AssertionError(f"Missing measured Rocket Fly trip in {label} mode")
            rocket_fly_results[label] = line.removeprefix(marker)
            if enabled:
                from xgba_rocket_lcd_gif import encode_rocket_lcd_gif
                encode_rocket_lcd_gif(output, output / "emerald-rocket-reward-return.gif")
            print(line, flush=True)
            if enabled:
                returned = "PASS_XGBA_ROCKET_NPC_AND_RETURN target=emerald "
                result = next((ln for ln in fly_log.splitlines() if ln.startswith(returned)), "")
                if not result:
                    raise AssertionError("Missing real NPC reward and return flight in Emerald")
                rocket_return = result.removeprefix(returned)
                if "save_tested=1" not in rocket_return:
                    raise AssertionError("Native round trip did not reach its save proof")
                print(result, flush=True)
        if trainer_battle:
            expected = (f"PASS_XGBA_RHH_NATIVE_TRAINER_BATTLE "
                        f"target={target} enabled={int(enabled)}")
            if expected not in log or "lease_released=1" not in log:
                raise AssertionError(f"native {target} {label} trainer battle acceptance failed")
            pokemon_line = next((line for line in log.splitlines()
                                 if line.startswith("PASS_XGBA_RHH_NATIVE_POKEMON_BATTLE "
                                                    f"target={target} enabled={int(enabled)} ")), "")
            if "lease_released=1" not in pokemon_line or "front_species=74 back_species=1 " not in pokemon_line:
                raise AssertionError(f"native {target} {label} Pokemon battle acceptance failed")
            pokemon_tokens[label] = {key: re.search(rf"\b{key}=(\S+)", pokemon_line).group(1)
                                     for key in ("front_hash", "back_hash", "front_source_hash",
                                                 "back_source_hash", "front_palette", "back_palette")}
            lifecycle_line = next((line for line in log.splitlines()
                                   if line.startswith("PASS_XGBA_RHH_NATIVE_BATTLE_EXIT_REENTRY "
                                                      f"target={target} enabled={int(enabled)} ")), "")
            for token in ("battles=2", "exits=1", "outcome=1", "opponent_damaged=1",
                          "controls_unlocked=1", "cross_owner=0", "dma_dangling=0",
                          "lease_released=1"):
                if f" {token} " not in lifecycle_line:
                    raise AssertionError(f"native {target} {label} battle exit/reentry acceptance failed: {token}")
            if int(re.search(r"\bactions=(\d+)", lifecycle_line).group(1)) < 1:
                raise AssertionError(f"native {target} {label} battle had no real player action")
            if int(re.search(r"\bdma_checks=(\d+)", lifecycle_line).group(1)) < 100:
                raise AssertionError(f"native {target} {label} DMA lease scan too short")
            lifecycle_tokens[label] = {key: re.search(rf"\b{key}=(\S+)", lifecycle_line).group(1)
                                       for key in ("trainer_hash", "front_hash", "back_hash",
                                                   "front_palette", "back_palette")}
            if any(lifecycle_tokens[label][key] != pokemon_tokens[label][key]
                   for key in ("front_hash", "back_hash", "front_palette", "back_palette")):
                raise AssertionError(f"native {target} {label} reentry battle sprites differ from first battle")
            pressure_line = next((line for line in log.splitlines()
                                  if line.startswith("PASS_XGBA_RHH_NATIVE_BATTLE_ALLOCATOR_PRESSURE "
                                                     f"target={target} enabled={int(enabled)} ")), "")
            for token in ("battles=2", "exits=2", "outcome=1", "allocator_exhausted=1",
                          "lease_untouched=1", "cross_owner=0", "dma_dangling=0"):
                if f" {token} " not in pressure_line:
                    raise AssertionError(f"native {target} {label} allocator pressure unverified: {token}")
            pressure_tokens[label] = {key: int(re.search(rf"\b{key}=(\d+)", pressure_line).group(1))
                                      for key in ("allocator_bytes", "allocator_blocks", "allocator_restored_bytes", "dma_checks", "actions")}
            pressure = pressure_tokens[label]
            if (pressure["allocator_bytes"] < 16384 or pressure["allocator_blocks"] < 1
                    or pressure["allocator_restored_bytes"] != pressure["allocator_bytes"]
                    or pressure["dma_checks"] < 100
                    or pressure["actions"] <= int(re.search(r"\bactions=(\d+)", lifecycle_line).group(1))):
                raise AssertionError(f"native {target} {label} allocator recovery or repeat battle invalid")
            churn_line = next((line for line in log.splitlines()
                               if line.startswith("PASS_XGBA_RHH_NATIVE_BATTLE_MAP_CHURN "
                                                  f"target={target} enabled={int(enabled)} ")), "")
            for token in ("round_trips=4", "transitions=8", "cross_owner=0",
                          "dma_dangling=0", "lease_intact=1"):
                if f" {token} " not in churn_line:
                    raise AssertionError(f"native {target} {label} map churn unverified: {token}")
            churn = {key: int(re.search(rf"\b{key}=(\d+)", churn_line).group(1))
                     for key in ("map_loads", "source_maps", "field_leases", "dma_checks")}
            if (churn["map_loads"] < 8 or churn["dma_checks"] <= pressure["dma_checks"]
                    or (enabled and (churn["source_maps"] < 8 or churn["field_leases"] < 8))
                    or (not enabled and (churn["source_maps"] or churn["field_leases"]))):
                raise AssertionError(f"native {target} {label} map churn lease or load coverage invalid")
            churn.update({key: re.search(rf"\b{key}=([0-9a-f]{{8}})", churn_line).group(1)
                          for key in ("route_hash", "town_hash")})
            churn_tokens[label] = churn
            cache_line = next((line for line in log.splitlines()
                               if line.startswith("PASS_XGBA_RHH_NATIVE_BATTLE_CACHE_CHURN "
                                                  f"target={target} enabled={int(enabled)} ")), "")
            for token in ("battles=3", "exits=3", "outcome=1", "pressure_passes=2",
                          "lease_intact=1", "cross_owner=0", "dma_dangling=0",
                          "fresh_sprites=1", "map_restored=1", "resumed_map_audited=1"):
                if f" {token} " not in cache_line:
                    raise AssertionError(f"native {target} {label} post-churn battle unverified: {token}")
            cache = {key: int(re.search(rf"\b{key}=(\d+)", cache_line).group(1))
                     for key in ("actions", "allocator_bytes", "allocator_restored_bytes", "dma_checks")}
            if (cache["actions"] <= pressure["actions"] or cache["allocator_bytes"] < 16384
                    or cache["allocator_restored_bytes"] != cache["allocator_bytes"]
                    or cache["dma_checks"] <= churn["dma_checks"]):
                raise AssertionError(f"native {target} {label} post-churn recovery coverage invalid")
            cache.update({key: re.search(rf"\b{key}=([0-9a-f]{{8}})", cache_line).group(1)
                          for key in ("trainer_hash", "front_hash", "back_hash",
                                      "front_palette", "back_palette", "town_hash")})
            if (any(cache[key] != lifecycle_tokens[label][key] for key in lifecycle_tokens[label])
                    or cache["town_hash"] != churn["town_hash"]):
                raise AssertionError(f"native {target} {label} post-churn graphics/map identity mismatch")
            cache_tokens[label] = cache
            quiet_line = next((line for line in log.splitlines()
                               if line.startswith("PASS_XGBA_RHH_NATIVE_LIFECYCLE_QUIESCENT "
                                                  f"target={target} enabled={int(enabled)} ")), "")
            for token in ("gfx_pending=0", "page_resident=0", "lease_owner=0", "dma_dangling=0"):
                if f" {token} " not in quiet_line:
                    raise AssertionError(f"native {target} {label} lifecycle left outstanding resources: {token}")
            gfx = {key: int(re.search(rf"\b{key}=(\d+)", quiet_line).group(1))
                   for key in ("gfx_granted", "gfx_released", "gfx_refused")}
            if gfx["gfx_granted"] != gfx["gfx_released"] or (not enabled and gfx["gfx_granted"]):
                raise AssertionError(f"native {target} {label} graphics lease accounting invalid")
            lifecycle_quiescent[label] = gfx
        elif overworld_play:
            expected = (f"PASS_RHH_REAL_OVERWORLD_NATIVE "
                        f"target={target} enabled={int(enabled)}")
            if expected not in log:
                raise AssertionError(f"native {target} {label} real player-controlled route acceptance failed")
        elif map_smoke:
            expected = (f"PASS_XGBA_RHH_NATIVE_REAL_FIELD_LOADER "
                        f"target={target} enabled={int(enabled)}")
            if expected not in log or "map_bytes=" not in log:
                raise AssertionError(f"native {target} {label} original field loader unverified")
        else:
            expected = (f"PASS_XGBA_RHH_EXPANSION_NATIVE_GUEST_MMIO "
                        f"target={target} enabled={int(enabled)}")
            if expected not in log or "page_intact_after_frames=1" not in log:
                raise AssertionError(f"native {target} {label} protected-page proof not accepted")
        captures = ([output / f"rhh-{target}-trainer-battle-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-pokemon-battle-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-battle-exit-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-battle-reentry-trainer-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-battle-reentry-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-battle-pressure-exit-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-battle-map-churn-route-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-battle-map-churn-town-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-battle-post-churn-trainer-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-battle-post-churn-pokemon-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-battle-post-churn-exit-{'external' if enabled else 'fallback'}.png",
                     output / f"rhh-{target}-flash-cold-continue-{'external' if enabled else 'fallback'}.png"]
                    if trainer_battle else
                    [output / f"rhh-{target}-{'external' if enabled else 'fallback'}-{stage}.png"
                     for stage in ("00-initial-real-town","01-dpad-movement","02-after-north")]
                    if overworld_play else [output / f"expansion-{target}-{label}.png"])
        if rocket_fly_leg:
            mode = "external" if enabled else "fallback"
            captures.extend(output / f"rhh-emerald-{mode}-rocket-{name}.png"
                            for name in ("00-home", "01-fly-menu", "02-result"))
            if enabled:
                captures.extend(output / f"rhh-emerald-external-rocket-{name}.png"
                                for name in ("03-reward", "04-duplicate", "05-returned"))
        from PIL import Image
        for filename in captures:
            if not filename.is_file() or filename.stat().st_size <= 64:
                raise AssertionError(f"real mGBA LCD capture missing: {filename.name}")
            with Image.open(filename) as image:
                if image.size != (240, 160):
                    raise AssertionError("native screenshot is not real GBA LCD size")
                if len(set(image.convert("RGB").getdata())) <= 8:
                    raise AssertionError(f"RHH LCD image blank or monochrome: {filename.name}")
        outputs[label] = log
        if flash_probe:
            flash_results[label]["cold_screenshot_sha256"] = hashlib.sha256(
                captures[-1].read_bytes()).hexdigest()
    if trainer_battle and pokemon_tokens["enabled"] != pokemon_tokens["disabled"]:
        raise AssertionError("enabled and disabled Pokemon battle sprites/palettes differ")
    if trainer_battle and lifecycle_tokens["enabled"] != lifecycle_tokens["disabled"]:
        raise AssertionError("enabled and disabled re-entered battle sprites/palettes differ")

    if trainer_battle and any(churn_tokens["enabled"][key] != churn_tokens["disabled"][key]
                              for key in ("route_hash", "town_hash")):
        raise AssertionError("enabled and disabled post-battle map grids differ")

    if trainer_battle and any(cache_tokens["enabled"][key] != cache_tokens["disabled"][key]
                              for key in ("trainer_hash", "front_hash", "back_hash",
                                          "front_palette", "back_palette", "town_hash")):
        raise AssertionError("enabled and disabled post-churn resource identities differ")

    report = {
        "rocket_fixture_build_boot_smoke": rocket_fixture,
        "rocket_fly_first_leg": rocket_fly_results,
        "rocket_npc_and_return_before_save": rocket_return,
        "framework": "rh-hideout/pokeemerald-expansion",
        "release_tag": adapter.VALIDATED_RELEASE,
        "upstream_sha": upstream_sha,
        "target": target,
        "native_mgba_sha": mgba_sha,
        "guest_mmio_abi": 1,
        "source_rom_sha256": game_sha,
        "source_rom_bytes": len(game_bytes),
        "guest_ewram_proof_address": f"0x{proof_address:08x}",
        "resource_id": resource_id,
        "external_resource_offset": RESOURCE_OFFSET,
        "external_payload_sha256": hashlib.sha256(PAGE_PAYLOAD).hexdigest(),
        "external_resource_bytes": RESOURCE_SIZE,
        "actual_16k_page_intact_after_game_frames": not map_smoke,
        "map_tileset_loader_source_native_verified": map_smoke or overworld_play,
        "player_controlled_overworld_verified": overworld_play,
        "original_town_to_route_native_acceptance": overworld_play,
        "map_tileset_real_source_page_count": sum(not e["id"].startswith(("rhh.trainer.", "rhh.mon.")) for e in page_entries),
        "trainer_provider_page_count": sum(e["id"].startswith("rhh.trainer.") for e in page_entries),
        "pokemon_provider_page_count": sum(e["id"].startswith("rhh.mon.") for e in page_entries),
        "gameplay_map_rendering_verified": overworld_play,
        "heap_bytes_reserved_for_xgba_page": RESOURCE_SIZE,
        "real_expanded_guest_provider_reads_verified": True,
        "same_source_built_rom_enabled_and_disabled": True,
        "original_source_restored": True,
        "actual_lcd_frames": 22 if trainer_battle else 6 if overworld_play else 2,
        "native_enabled": outputs["enabled"],
        "native_disabled": outputs["disabled"],
        "native_trainer_battle_verified": trainer_battle,
        "native_pokemon_battle_verified": trainer_battle,
        "native_battle_exit_reentry_verified": trainer_battle,
        "native_battle_allocator_pressure_verified": trainer_battle and len(pressure_tokens) == 2,
        "native_battle_allocator_pressure": pressure_tokens,
        "native_battle_map_churn_verified": trainer_battle and len(churn_tokens) == 2,
        "native_battle_map_churn": churn_tokens,
        "native_battle_cache_churn_verified": trainer_battle and len(cache_tokens) == 2,
        "native_battle_cache_churn": cache_tokens,
        "native_lifecycle_quiescent_verified": trainer_battle and len(lifecycle_quiescent) == 2,
        "native_lifecycle_quiescent": lifecycle_quiescent,
        "not_proven": ("native trainer and Pokemon graphics, three battles, two allocator recoveries and repeated map transitions; scripted NPC trainer flow and Flash cold restart still unproven"
                       if trainer_battle else
                       "scripted NPC interactions, battles and Flash cold restart"
                       if overworld_play else
                       "native playable map transition/render, NPCs, battle sprites or Flash save"),
    }
    if flash_probe:
        flash_ok = (set(flash_results) == {"enabled", "disabled"}
                    and all(r["phase_processes"] == 3 and r["write_requests"] == 1
                            and r["valid_unchanged"] and r["corrupt_refused_unchanged"]
                            and r["cold_screenshot_sha256"] and r["cold_field_flags"]
                            for r in flash_results.values())
                    and bool(flash_results["enabled"]["cold_provider_reads"])
                    and not flash_results["disabled"]["cold_provider_reads"])
        if not flash_ok:
            raise AssertionError("Native Flash cold restart evidence incomplete")
        report["native_flash_cold_continue_verified"] = True
        report["native_flash_cold_restart_verified"] = True
        rebuilt = rebuild_provider_entries(
            source, target, output / "private-verify",
            [first, "LAYOUT_ROUTE101" if target == "emerald" else "LAYOUT_ROUTE1"], png)
        shutil.rmtree(output / "private-verify")
        clean = not r7.run(["git", "-C", source, "status", "--porcelain"]).stdout.strip()
        published = [f.name for f in output.iterdir() if f.is_file()
                     and f.suffix in (".gba", ".sav", ".elf", ".ss0")]
        report["native_integrated_session"] = verify_integrated_session(
            flash_results=flash_results, cache_tokens=cache_tokens, churn_tokens=churn_tokens,
            page_entries=page_entries, rebuilt_digest=provider_digest(rebuilt),
            source_clean_after=clean, published=published)
        report["native_integrated_session_verified"] = True
        report["native_flash_cold_continue"] = flash_results
        report["not_proven"] = "FireRed/LeafGreen physical hardware, other ROM hacks and pret/CFRU ABI"
    (output / f"{target}-proof.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    # Keep only public-compatible artifacts: exact proof and LCD images. The
    # generated private-style sidecar and manifest remain transient.
    external.unlink()
    manifest.unlink()
    if any(f.suffix in (".gba", ".sav", ".bin", ".elf", ".ss0") for f in output.iterdir()):
        raise AssertionError("Acceptance output contains ROM, save or binary data")
    if map_smoke or overworld_play or trainer_battle:
        shutil.rmtree(output / "private-source")
    shutil.rmtree(build)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--mgba", type=Path, required=True)
    parser.add_argument("--target", choices=adapter.TARGETS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--map-smoke", action="store_true")
    parser.add_argument("--overworld-play", action="store_true")
    parser.add_argument("--trainer-battle", action="store_true")
    parser.add_argument("--flash-probe", action="store_true")
    parser.add_argument("--rocket-fixture", action="store_true",
                        help="stage the authored page and verify the fixture ROM boots (not Fly acceptance)")
    parser.add_argument("--rocket-fly-leg", action="store_true",
                        help="also replay the first-leg Fly input in fresh Emerald processes")
    args = parser.parse_args()
    report = prove(args.source, args.mgba, args.target, args.output,
                   map_smoke=args.map_smoke,
                   overworld_play=args.overworld_play,
                   trainer_battle=args.trainer_battle, flash_probe=args.flash_probe,
                   rocket_fixture=args.rocket_fixture, rocket_fly_leg=args.rocket_fly_leg)
    print("PASS_XGBA_RHH_NATIVE_INTEGRATION",
          report["target"], report["upstream_sha"],
          report["native_mgba_sha"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
