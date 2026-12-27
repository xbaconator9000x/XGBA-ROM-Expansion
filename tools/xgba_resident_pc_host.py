"""Single-core desktop/libretro shared PC frame host (R109).

The reviewed checkpoint is the only cold-save source. All input advances
through this host; the existing selector coordinator owns page transactions.
No ROM switching, Android/JNI or arbitrary native page API is implied.
"""
from threading import Lock, get_ident
from xgba_rr_held_xp_battle import NativeSession, KEYS
from xgba_resident_pc_coordinator import ResidentPC, Status
from xgba_shared_pc_ledger import require

# The libretro core is a process-wide singleton; concurrent mounts are unsafe.
_mount = Lock()


class PCHost:
    """One trusted core, on one owning thread, with mandatory per-frame poll.

    Construct with a previously initialized, verified Checkpoint. step() is
    suitable for UI frame loops, not a script that directly writes guest RAM.
    The returned notices and actual frame count let a caller stop on failure.
    """
    def __init__(self, core, checkpoint, *, direct=False):
        self._owner = get_ident()
        self._closed = True
        self._fault = None
        self._busy = False
        require(_mount.acquire(blocking=False), 'another resident PC core is mounted')
        session = None
        starting = False
        try:
            _, flash, _ = checkpoint.recover()
            starting = True
            if direct:
                from xgba_pc_direct_core import DirectCore
                session = DirectCore(core, checkpoint.cart, flash)
            else:
                session = NativeSession(core, checkpoint.cart, flash)
            self._pc = ResidentPC(checkpoint, session)
            self._session = session
            self._closed = False
        except BaseException:
            # If the native constructor did not return, its global core
            # state is unknown. Do not allow another mount in this process.
            if session is not None:
                session.close()  # a failed native close also keeps the lock
                _mount.release()
            elif not starting:
                _mount.release()
            raise

    def _assert_owner(self):
        require(get_ident() == self._owner and not self._closed,
                'resident PC host closed or wrong worker thread')

    def step(self, key=None, frames=1):
        """Run one native key or neutral input for 1..3600 frames.

        The physical key is cleared immediately after each retro_run, before
        the host polls the paused core. A fault seals further gameplay until
        an explicit close/reopen from the verified paired checkpoint.
        """
        self._assert_owner()
        require(not self._busy, 'reentrant resident PC step')
        require(key is None or type(key) == str and key in KEYS, 'invalid native input')
        require(type(frames) is int and 1 <= frames <= 3600, 'invalid frame batch')
        if self._fault:
            return 0, (Status('faulted',self._fault),)
        count = 0
        s = self._session

        def frame():
            nonlocal count
            if hasattr(s,"run_frame"):
                s.run_frame(key);count += 1;return
            s.key_id = 0 if key is None else KEYS[key]+1
            try:
                s.lib.retro_run()
                count += 1
            finally:
                s.key_id = 0

        self._busy = True
        try:
            notices = self._pc.advance(frame, frames)
            for notice in notices:
                if notice.kind == 'faulted':
                    self._fault = notice.message
            return count, notices
        except Exception:
            # Unexpected core/observer exceptions are not permission to take
            # another frame: the native and durable view may have diverged.
            self._fault = 'Shared PC host stopped. Reload the paired checkpoint.'
            return count, (Status('faulted',self._fault),)
        finally:
            self._busy = False

    def image(self):
        self._assert_owner()
        return self._session.image()

    def close(self):
        if self._closed:
            return
        self._assert_owner()
        require(not self._busy, 'resident PC step still active')
        self._closed = True
        self._session.close()  # if this fails, process restart is mandatory
        _mount.release()

    def __enter__(self):
        self._assert_owner()
        return self

    def __exit__(self, *_):
        self.close()
