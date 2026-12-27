# R109: per-frame desktop shared PC host

R108 supplied the canonical paired checkpoint, scoped request receiver and
transaction rollback. R109 makes it callable from the existing desktop
libretro frame entry point without requiring a controller script to manually
arm or consume selectors. It is a deliberately single-core host; the
six-world C visual coordinator and Android/JNI remain separate.

Trusted setup creates or recovers an R108 `Checkpoint` from the exact reviewed
cartridge, original donor and ownership binding registry. The application uses:

```python
from xgba_resident_pc_host import PCHost
with PCHost(core_library, checkpoint) as host:
    count, notices = host.step('a', 1)
    pixels = host.image()
```

Use `None` for neutral input, the existing libretro key symbols for physical
buttons, and render the notices returned by `step`. Each actual native frame
is run separately, with input released before the paused-core PC poll.
Only the reviewed in-game decimal selector issues a page request. A host
does not accept a numeric logical box, raw memory addresses, or a substitute
cartridge from the user UI. Cold start takes Flash and the canonical store
from the same paired file. Only one libretro core can be mounted within this
host per process, and all calls must use its owner thread. Uncertain
publication or unexpected frame errors stop further gameplay until recovery;
a failed native mount or close requires process restart.

Tests cover both reviewed profile transaction paths using fictional
native-shaped Flash and RAM, including automatic selector arm/commit,
cold checkpoint remount, single-core lock, thread ownership, release of
physical keys and stopping on a frame error. A separate compiled fictional
libretro ABI shared library supplies real C frame/input/video and memory
descriptor callbacks through the unmodified ctypes NativeSession, exercising
an actual C library call on each frame and actual pointer read/write through
the R108 transaction. It is not a native GBA/cartridge gameplay test.

R105/R106 actual native acceptance remains previously verified; R109 does
not reproduce those results. Exact donor and fixture files were not present
in the current working environment. Still outstanding: focused actual native
R109 runtime acceptance using the reviewed private donor inputs and
integration of the shared coordinator in the production multi-resident
C/JNI runtime. This change is not an Android build or release.
