"""Build the pinned Linux XGBA player without installing anything system-wide."""
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "integration" / "mgba" / "apply_core_patch.py"
UPSTREAM = "https://github.com/mgba-emu/mgba.git"
ABI = b"XGBA-CREATOR-SDL-1\n"
DEPENDENCIES = "build-essential cmake git pkg-config libsdl2-dev libpng-dev"


def _patcher():
    spec = importlib.util.spec_from_file_location("xgba_player_core_patch", PATCH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def _git(checkout, *args):
    return _run("git", "-C", checkout, *args, stdout=subprocess.PIPE).stdout


def _checkout(build, patcher):
    source = build / "mgba-source"
    stamp_path = Path(".git") / "xgba-creator-source"
    patch_id = hashlib.sha256(PATCH.read_bytes()).hexdigest().encode("ascii")

    def fingerprint(directory):
        if _git(directory, "rev-parse", "HEAD").strip() != patcher.PIN.encode("ascii"):
            raise ValueError("Cached mGBA is not the pinned revision. Use a fresh --build-dir.")
        extra = _git(directory, "ls-files", "--others")
        if extra:
            raise ValueError("Cached mGBA has extra source files. Use a fresh --build-dir.")
        diff = _git(directory, "diff", "--no-ext-diff", "--binary", "HEAD", "--")
        return patch_id + b"\n" + hashlib.sha256(diff).hexdigest().encode("ascii") + b"\n"

    if source.exists() or source.is_symlink():
        stamp = source / stamp_path
        if source.is_symlink() or not stamp.is_file() or stamp.read_bytes() != fingerprint(source):
            raise ValueError("Cached mGBA sources changed. Use a fresh --build-dir to rebuild.")
        return source

    with tempfile.TemporaryDirectory(prefix=".xgba-player-source-", dir=build) as directory:
        staging = Path(directory)
        _run("git", "init", "-q", staging)
        _run("git", "-C", staging, "fetch", "--depth", "1", UPSTREAM, patcher.PIN)
        _run("git", "-C", staging, "checkout", "--detach", "--quiet", patcher.PIN)
        patcher.apply(staging)
        (staging / stamp_path).write_bytes(fingerprint(staging))
        staging.rename(source)
    return source


def _preflight():
    if sys.platform != "linux":
        raise ValueError("The creator player currently builds on Linux only.")
    missing = [tool for tool in ("git", "cmake", "make", "cc", "pkg-config") if not shutil.which(tool)]
    if not missing:
        missing = [lib + " development files" for lib in ("sdl2", "libpng")
                   if subprocess.run(["pkg-config", "--exists", lib], check=False).returncode]
    if missing:
        raise ValueError("Missing " + ", ".join(missing) +
                         ". On Debian/Ubuntu install: " + DEPENDENCIES)


def setup(build_dir=None, jobs=None):
    _preflight()
    import fcntl

    build = Path(build_dir or ROOT / "build" / "creator-player").resolve()
    build.mkdir(parents=True, exist_ok=True)
    if jobs is not None and not 1 <= jobs <= 64:
        raise ValueError("--jobs must be between 1 and 64.")
    commands = jobs or min(8, os.cpu_count() or 1)
    with (build / ".xgba-player-build.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("This player build is already running.") from exc
        pinned = _checkout(build, _patcher())
        _run("cmake", "-S", ROOT / "integration" / "mgba", "-B", build,
             "-GUnix Makefiles", "-DCMAKE_BUILD_TYPE=Release",
             "-DXGBA_BUILD_CREATOR_PLAYER=ON", f"-DXGBA_MGBA_CHECKOUT={pinned}")
        _run("cmake", "--build", build, "--target", "mgba-sdl", "--parallel", str(commands))
        player = build / "xgba-creator-player"
        result = _run(player, "--xgba-creator-abi", stdout=subprocess.PIPE, timeout=5)
        if result.stdout != ABI:
            raise ValueError("Built player did not identify itself as the XGBA creator player.")
    return player
