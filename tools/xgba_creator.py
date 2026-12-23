#!/usr/bin/env python3
"""Build the XGBA Emerald creator preview from your saved Porymap project."""

import argparse
from pathlib import Path
import shutil
import shlex
import subprocess
import sys


def preflight(project, bundle):
    if sys.platform != "linux":
        raise ValueError("this creator preview is supported on Linux only")
    if not all((project / path).is_file() for path in
               ("Makefile", "data/layouts/layouts.json", "data/maps/map_groups.json")):
        raise ValueError("open and save your project in Porymap, then pass its Emerald project folder")
    if bundle.exists() or bundle.is_relative_to(project):
        raise ValueError("choose a new bundle folder outside your project")
    missing = [name for name in ("git", "make") if not shutil.which(name)]
    if missing:
        raise ValueError("install these tools and try again: " + ", ".join(missing))


def build(project, bundle, *, external_cedar_tiles=False, external_gallery_tiles=False, jobs=4,
          preexternalize_grids=False, measure_resident=False, preexternalize_lab=False):
    from xgba_porymap_auto_spill import build_bundle
    return build_bundle(project, bundle, cold_recovery=True, cedar_native_guide=True,
                        external_cedar_tiles=external_cedar_tiles, external_gallery_tiles=external_gallery_tiles, jobs=jobs,
                        **({"preexternalize_grids": preexternalize_grids, "measure_resident": measure_resident}
                           if preexternalize_grids or measure_resident else {}),
                        **({"preexternalize_lab": True} if preexternalize_lab else {}))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build_cmd = commands.add_parser("build", help="build a saved Porymap project")
    build_cmd.add_argument("project", type=Path, help="folder opened in Porymap")
    build_cmd.add_argument("bundle", type=Path, help="new output folder outside the project")
    graphics = build_cmd
    graphics.add_argument("--external-cedar-tiles", action="store_true",
                           help="put the edited Lab secondary sheet in Cedar only")
    graphics.add_argument("--external-gallery-tiles", action="store_true",
                          help="use a separate indexed sheet in Gallery 0000 only")
    build_cmd.add_argument("--pre-externalize-grids", action="store_true",
                           help="place every reviewed linked authored room grid in the pack immediately")
    build_cmd.add_argument("--pre-externalize-lab", action="store_true",
                           help="also externalize the reviewed shared Lab secondary art")
    build_cmd.add_argument("--measure-resident", action="store_true",
                           help="also link an all-resident baseline to measure actual space saved")
    build_cmd.add_argument("--jobs", type=int, default=4, choices=range(1,65), metavar="1–64")
    art_cmd = commands.add_parser("setup-room-art", help="give the reviewed rooms separate tilesets in Porymap")
    art_cmd.add_argument("project", type=Path, help="pinned Emerald checkout with linked rooms")
    art_choice = art_cmd.add_mutually_exclusive_group()
    art_choice.add_argument("--room", metavar="MAP_XGBA_NAME", help="set up one creator-selected indoor room")
    art_choice.add_argument("--gallery", action="store_true", help="set up Cedar and Gallery 0000 together")
    verify_cmd = commands.add_parser("verify", help="check a built bundle before play")
    verify_cmd.add_argument("bundle", type=Path, help="folder with creator.gba and its sidecar")
    play_cmd = commands.add_parser("play", help="verify a bundle and open it in patched mGBA")
    play_cmd.add_argument("bundle", type=Path, help="folder with creator.gba and its sidecar")
    play_cmd.add_argument("--emulator", type=Path, help="override the XGBA SDL player path")
    setup_cmd = commands.add_parser("setup-player", help="build the pinned Linux player once")
    setup_cmd.add_argument("--build-dir", type=Path, help="override the default build/creator-player folder")
    setup_cmd.add_argument("--jobs", type=int, help="maximum parallel compiler jobs")
    args = parser.parse_args(argv)
    if args.command == "setup-room-art":
        from xgba_porymap_room_art import install
        try:
            paths = install(args.project, gallery=args.gallery, room=args.room)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            print(f"XGBA: {exc}", file=sys.stderr)
            return 1
        for path in paths:
            print(f"Edit this indexed PNG: {path}")
        print("Reopen the project in Porymap. Build as usual; no external-art flags needed.")
        return 0
    if args.command == "setup-player":
        from xgba_creator_setup import setup
        try:
            player = setup(args.build_dir, args.jobs)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            print(f"XGBA: {exc}", file=sys.stderr)
            return 1
        print(f"Verified XGBA player: {player}")
        print("Next: python3 tools/xgba_creator.py play YOUR_BUNDLE" +
              (f" --emulator {shlex.quote(str(player))}" if args.build_dir else ""))
        return 0
    if args.command == "play":
        from xgba_creator_play import play
        try:
            return play(args.bundle, args.emulator)
        except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as exc:
            print(f"XGBA: {exc}", file=sys.stderr)
            return 1
    if args.command == "verify":
        from xgba_creator_bundle import verify_bundle
        try:
            info = verify_bundle(args.bundle)
        except (OSError, ValueError, RecursionError) as exc:
            print(f"XGBA: {exc}", file=sys.stderr)
            return 1
        print(f"Bundle verified: {args.bundle.resolve()}")
        print(f"{info.rom_bytes:,} ROM bytes; {info.grid_count} external grids; {info.external_bytes:,} total external bytes.")
        if info.secondary_bytes:
            print(f"External secondary graphics: {info.secondary_bytes:,} bytes for {info.secondary_room}.")
        for room in info.external_rooms:
            print(f"External room: {room}")
        print("Files match. This check does not run the game; use patched mGBA for play.")
        return 0
    try:
        project, bundle = args.project.resolve(), args.bundle.resolve()
        preflight(project, bundle)
        print("Building saved Porymap files. XGBA will externalize reviewed linked grids." if args.pre_externalize_grids
              else "Building saved Porymap files. XGBA will choose which grids to spill.", file=sys.stderr, flush=True)
        stats = build(project, bundle, external_cedar_tiles=args.external_cedar_tiles,
                      external_gallery_tiles=args.external_gallery_tiles, jobs=args.jobs,
                      preexternalize_grids=args.pre_externalize_grids, measure_resident=args.measure_resident,
                      **({"preexternalize_lab": True} if args.pre_externalize_lab else {}))
    except subprocess.CalledProcessError as exc:
        cmd = Path(exc.cmd[0]).name if isinstance(exc.cmd, (tuple, list)) else "subprocess"
        if cmd == "git":
            detail = "Use the supported Emerald Git checkout, not a source archive. See the creator guide."
        else:
            detail = "Check the build output above and the pinned Emerald toolchain instructions."
        print(f"XGBA: {cmd} failed (exit {exc.returncode}). {detail}", file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError) as exc:
        message = str(exc)
        if message == "unverified Porymap project commit":
            from xgba_expansion_map_pages import ROOT_TAG_SHA
            message = f"Use the supported Emerald revision {ROOT_TAG_SHA}. See the creator guide."
        print(f"XGBA: {message}", file=sys.stderr)
        return 1

    print(f"Bundle ready: {bundle}")
    print(f"{stats['spilled_grid_count']} external grids; {stats['measured_post_spill_bytes']:,} linked ROM bytes.")
    if "measured_free_space_gain_bytes" in stats:
        print(f"Measured ROM space gained: {stats['measured_free_space_gain_bytes']:,} bytes "
              f"({stats['measured_external_free_bytes']:,} bytes free).")
    if stats.get("external_secondary_bytes"):
        print(f"{stats['external_secondary_bytes']:,} external secondary graphics bytes for {stats['external_secondary_room']}.")
    print("Keep creator.gba, creator-grid.bin, and creator-grid.json together.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
