"""Launch only the XGBA creator SDL frontend, with a private bundle-local save."""
from contextlib import ExitStack
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile

from xgba_creator_bundle import verify_bundle


def _open_regular(stack, path, flags):
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    stack.callback(os.close, fd)
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
        raise ValueError(f"{path.name} must be a regular file.")
    return fd, st


def play(bundle, emulator=None):
    if sys.platform != "linux":
        raise ValueError("the XGBA creator player is supported on Linux only.")
    import fcntl

    bundle = Path(bundle).resolve()
    info = verify_bundle(bundle)
    root = Path(__file__).resolve().parents[1]
    emulator = Path(emulator or root / "build" / "creator-player" / "xgba-creator-player").resolve()
    if not emulator.is_file() or not os.access(emulator, os.X_OK):
        raise ValueError("XGBA creator player not found. Run xgba_creator.py setup-player first or pass --emulator.")
    probe = subprocess.run([emulator, "--xgba-creator-abi"], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=5, check=False)
    if probe.returncode or probe.stdout != b"XGBA-CREATOR-SDL-1\n":
        raise ValueError("this is not the XGBA creator player. Stock mGBA cannot load the sidecar.")

    with ExitStack() as stack:
        pack, _ = _open_regular(stack, bundle / "creator-grid.bin", os.O_RDONLY)
        save, save_stat = _open_regular(stack, bundle / "creator.sav", os.O_RDWR | os.O_CREAT)
        if save_stat.st_nlink != 1 or save_stat.st_size not in (0, 128 * 1024, 128 * 1024 + 16):
            raise ValueError("creator.sav is not an isolated Emerald Flash save. Back it up before starting a new one.")
        try:
            fcntl.flock(save, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("this bundle is already open. Close its other player window first.") from exc

        # File descriptors stay open until the child exits. A temporary stream,
        # not arguments in a shell, carries bounded metadata (no ROM/pack copy).
        index = stack.enter_context(tempfile.TemporaryFile())
        index.write(struct.pack("<4sIII32s", b"XCP1", pack, save, len(info.entries),
                                bytes.fromhex(info.rom_sha256)))
        for group_id, length, digest in info.entries:
            index.write(struct.pack("<HH32s", group_id, length, digest))
        index.seek(0)
        print(f"Opening verified bundle: {bundle}\nSave: {bundle / 'creator.sav'}", flush=True)
        return subprocess.run([emulator, "-2", "--", bundle / "creator.gba"], stdin=index,
                              pass_fds=(pack, save), check=False).returncode
