#!/usr/bin/env python3
"""Validate and exercise complete donor cartridges; never writes donor ROMs."""
from __future__ import annotations

import argparse
import ctypes as C
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import sys


# Exact owner-supplied inputs. Additions require a new observed donor profile.
CAMPAIGNS = {
    "rocket": (32 << 20, "5a02069e9e1166290eb84ea98835158c54a91987ff81d26c210832b238a077ca"),
    "hoenn": (16 << 20, "a9dec84dfe7f62ab2220bafaef7479da0929d066ece16a6885f6226db19085af"),
    "heart-soul": (32 << 20, "cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191"),
    "firered": (16 << 20, "3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac"),
    "unbound": (32 << 20, "7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7"),
    "monomyth": (32 << 20, "9001ae5e45e75c48582ed8c041d995e69685233a171abc1f2507715b68cd20ca"),
}


def verify(name, file):
    bound, expect = CAMPAIGNS[name]
    digest = hashlib.sha256()
    with Path(file).open("rb") as stream:
        header = stream.read(0xC0)
        total = len(header)
        digest.update(header)
        while chunk := stream.read(1024 * 1024):
            total += len(chunk)
            if total > bound:
                raise ValueError(f"{name}: oversized ROM")
            digest.update(chunk)
    if total != bound or digest.hexdigest() != expect:
        raise ValueError(f"{name}: not the pinned complete original donor")
    if header[0xB2] != 0x96 or header[0xBD] != (-sum(header[0xA0:0xBD]) - 0x19) & 255:
        raise ValueError(f"{name}: invalid GBA header")
    return {"bytes": total, "sha256": expect}


def check_manifest(data):
    if not isinstance(data, dict) or set(data) != set(CAMPAIGNS):
        raise ValueError("provide exactly the six campaign IDs")
    resolved = {name: Path(data[name]).resolve(strict=True) for name in CAMPAIGNS}
    if len(set(resolved.values())) != len(CAMPAIGNS):
        raise ValueError("each campaign must use a different original ROM path")
    return resolved


def boot(name, rom, core, checkpoint_file, restore=False, *, warmup=500, replay_frames=90, held_input=False):
    rom = Path(rom).resolve()
    verify(name, rom)
    gba = C.CDLL(str(Path(core).resolve()))
    U, V, S = C.c_uint, C.c_void_p, C.c_size_t
    frames, pressed = [], set()
    RETRO_PIX_FMT = {0: 2, 1: 4, 2: 2}
    pixel_fmt = 0

    @C.CFUNCTYPE(C.c_bool, U, V)
    def environment(cmd, pointer):
        nonlocal pixel_fmt
        if cmd == 10:
            requested = C.cast(pointer, C.POINTER(C.c_int))[0]
            if requested not in RETRO_PIX_FMT:
                return False
            pixel_fmt = requested
            return True
        return False

    @C.CFUNCTYPE(None, V, U, U, S)
    def video(pointer, width, height, pitch):
        if pointer and (width, height) == (240, 160):
            row_width = width * RETRO_PIX_FMT[pixel_fmt]
            if pitch >= row_width:
                pixels = C.string_at(pointer, pitch * height)
                frames.append(hashlib.sha256(b"".join(
                    pixels[y*pitch:y*pitch+row_width] for y in range(height)
                )).hexdigest())

    @C.CFUNCTYPE(None)
    def poll():
        pass

    @C.CFUNCTYPE(C.c_int16, U, U, U, U)
    def key(port, device, index, button):
        return int(port == 0 and device == 1 and index == 0 and button in pressed)

    @C.CFUNCTYPE(None, C.c_int16, C.c_int16)
    def audio(left, right):
        pass

    @C.CFUNCTYPE(S, V, S)
    def batch(pointer, size):
        return size

    for callback, value in (("environment", environment), ("video_refresh", video),
                            ("input_poll", poll), ("input_state", key),
                            ("audio_sample", audio), ("audio_sample_batch", batch)):
        getattr(gba, "retro_set_" + callback)(value)
    gba.retro_init()

    class Game(C.Structure):
        _fields_ = [("path", C.c_char_p), ("data", V), ("size", S), ("meta", C.c_char_p)]

    raw = C.create_string_buffer(rom.read_bytes())
    game = Game(str(rom).encode(), C.cast(raw, V), rom.stat().st_size, None)
    gba.retro_load_game.restype = C.c_bool
    if not gba.retro_load_game(C.byref(game)):
        raise RuntimeError(f"{name}: core refused complete ROM")
    try:
        gba.retro_serialize_size.restype = S
        gba.retro_serialize.restype = C.c_bool
        gba.retro_unserialize.restype = C.c_bool
        for _ in range(warmup):
            gba.retro_run()
        checkpoint = C.create_string_buffer(gba.retro_serialize_size())
        if restore:
            saved = checkpoint_file.read_bytes()
            if len(saved) != len(checkpoint):
                raise RuntimeError(f"{name}: checkpoint is not from this core")
            C.memmove(checkpoint, saved, len(saved))
            if not gba.retro_unserialize(checkpoint, len(checkpoint)):
                raise RuntimeError(f"{name}: checkpoint refused in fresh core")
        else:
            if not gba.retro_serialize(checkpoint, len(checkpoint)):
                raise RuntimeError(f"{name}: serialization unavailable")
            with checkpoint_file.open("xb") as stream:
                stream.write(checkpoint.raw)

        def replay():
            start = len(frames)
            for i in range(replay_frames):
                pressed.clear()
                if (4<=i<16 or 45<=i<56) if held_input else i in (4, 45):
                    pressed.add(3)
                if (25<=i<35 or 62<=i<73) if held_input else i in (25, 62):
                    pressed.add(8)
                gba.retro_run()
            pressed.clear()
            return frames[start:]

        first = replay()
        if not gba.retro_unserialize(checkpoint, len(checkpoint)):
            raise RuntimeError(f"{name}: native replay state refused")
        second = replay()
        if len(first) != replay_frames or len(set(first)) < 2 or first != second:
            raise RuntimeError(f"{name}: native LCD replay was not deterministic")
        return {"frames": len(first), "distinct_lcd": len(set(first)),
                "lcd_trace_sha256": hashlib.sha256("".join(first).encode()).hexdigest(),
                "native_checkpoint_replayed": True}
    finally:
        gba.retro_unload_game()
        gba.retro_deinit()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path)
    p.add_argument("--core", type=Path, required=True)
    p.add_argument("--worker", choices=CAMPAIGNS)
    p.add_argument("--rom", type=Path)
    p.add_argument("--checkpoint", type=Path, help=argparse.SUPPRESS)
    p.add_argument("--restore", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.worker:
        if not args.rom or not args.checkpoint:
            p.error("--worker requires a ROM and checkpoint")
        print(json.dumps(boot(args.worker, args.rom, args.core, args.checkpoint, args.restore)))
        return
    paths = check_manifest(json.loads(args.manifest.read_text()))
    result = {}
    with tempfile.TemporaryDirectory(prefix="xgba-whole-campaign-") as session:
        def run_worker(name, restore=False):
            command = [sys.executable, str(Path(__file__).resolve()), "--worker", name,
                       "--rom", str(paths[name]), "--core", str(args.core.resolve()),
                       "--checkpoint", str(Path(session) / (name + ".state"))]
            if restore:
                command.append("--restore")
            proc = subprocess.run(command, capture_output=True, text=True, timeout=60)
            if proc.returncode:
                raise RuntimeError(f"{name}: {proc.stderr.strip() or 'native worker failed'}")
            return json.loads(proc.stdout)

        for name in paths:
            identity = verify(name, paths[name])
            identity.update(run_worker(name))
            result[name] = identity
        # Every cartridge is resumed from its own checkpoint only after all
        # other originals have run; each worker loads an independent core.
        for name, identity in result.items():
            restored = run_worker(name, restore=True)
            if restored["lcd_trace_sha256"] != identity["lcd_trace_sha256"]:
                raise RuntimeError(f"{name}: fresh-core replay differs")
            if verify(name, paths[name]) != {k: identity[k] for k in ("bytes", "sha256")}:
                raise RuntimeError(f"{name}: donor changed")
            identity["fresh_core_checkpoint_replayed"] = True
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
