"""Read a stable saved Porymap project into an isolated Linux build checkout."""
from contextlib import contextmanager
from pathlib import Path
import os
import shutil
import stat
import subprocess
import tempfile

from xgba_expansion_map_pages import ROOT_TAG_SHA
from xgba_porymap_creator import need

_AUTHORABLE = {"data", "graphics", "sound"}


def _git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def _inventory(root):
    """Record saved file identities without creating anything in the editor tree."""
    tracked = _git(root, "ls-files", "--cached", "--stage", "-z").split(b"\0")[:-1]
    paths = set()
    for row in tracked:
        raw_meta, raw_name = row.split(b"\t", 1)
        mode, _, stage = raw_meta.split()
        need(mode in (b"100644", b"100755") and stage == b"0",
             "creator snapshot requires ordinary, merged tracked source files")
        paths.add(Path(os.fsdecode(raw_name)))
    for raw_name in _git(root, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0")[:-1]:
        relative = Path(os.fsdecode(raw_name))
        if relative.parts[0] in _AUTHORABLE:
            paths.add(relative)
    out = {}
    for relative in sorted(paths):
        need(not relative.is_absolute() and ".." not in relative.parts
             and ".git" not in relative.parts, "invalid creator source path")
        path = root / relative
        need(path.resolve() == path, f"symlink not allowed in creator source: {relative}")
        try:
            st = path.lstat()
        except FileNotFoundError:
            continue  # A tracked deletion in the saved worktree is intentional.
        need(stat.S_ISREG(st.st_mode), f"not a regular creator source file: {relative}")
        out[relative] = st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns
    return out


@contextmanager
def creator_snapshot(root, *, revision=ROOT_TAG_SHA):
    """Yield a writable local snapshot and a guard for stale editor revisions."""
    root = Path(root).resolve()
    top = Path(os.fsdecode(_git(root, "rev-parse", "--show-toplevel").rstrip(b"\n")))
    need(top == root, "select the root of the saved Porymap Git project")
    head = _git(root, "rev-parse", "HEAD").strip().decode("ascii")
    need(head == revision, "unverified Porymap project commit")
    before = _inventory(root)

    def guard():
        need(_git(root, "rev-parse", "HEAD").strip().decode("ascii") == head
             and _inventory(root) == before,
             "Porymap project changed during build; save and build again")

    # Only the isolated checkout gets the writable copies and native probes.
    # The clone's alternates reference Git objects, never authoring files.
    temp_root = Path(tempfile.gettempdir()).resolve()
    need(not temp_root.is_relative_to(root), "creator snapshot needs a temporary directory outside the project")
    with tempfile.TemporaryDirectory(prefix="xgba-porymap-build-", dir=temp_root) as temporary:
        snapshot = Path(temporary) / "project"
        subprocess.run(["git", "clone", "--quiet", "--shared", "--no-checkout", "--",
                        str(root), str(snapshot)], check=True)
        subprocess.run(["git", "-C", str(snapshot), "update-ref", "--no-deref", "HEAD", head], check=True)
        subprocess.run(["git", "-C", str(snapshot), "read-tree", head], check=True)
        for relative in before:
            src = root / relative
            need(src.resolve() == src and src.is_file(), f"creator source changed while copying: {relative}")
            dest = snapshot / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            dest.chmod(stat.S_IMODE(before[relative][2]) | stat.S_IWUSR)
        guard()
        yield snapshot, guard
