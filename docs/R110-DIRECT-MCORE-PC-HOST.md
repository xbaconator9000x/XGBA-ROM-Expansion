# R110: actual native mCore PC host boundary

The existing R108 paired checkpoint and R109 per-frame resident-PC host
can now run through mGBA's direct native core, not a libretro singleton.
Use the opt-in trusted desktop path:

```python
with PCHost(path_to_libxgba_pc_core, checkpoint, direct=True) as host:
    count, notices = host.step("a", 1)
```

The C library owns one volatile mCore, ROM copy, framebuffer, and RAM/Flash
state. Its public mount checks the exact R105/R106 selector ROM SHA-256,
accepts exactly 128KiB of Flash and confirms byte-exact initial hydration.
It does not mount arbitrary ROMs through this API. Only the native paused
EWRAM/IWRAM read domain is exposed; compare-byte writes are EWRAM-only
and stale values refuse. Flash access is full geometry, never active-bank
only. One actual native frame runs per call with keys released before
return. The Python PCHost owns the thread and serialized polling;
the trusted R108 service remains the authority for exact context,
ownership, byte-range plans, rollback and durable checkpoint publication.
No external guest memory input is exposed by application UI.

Verification: build the actual pinned patched mGBA library and both direct
C target and smoke:

```sh
cmake -S integration/mgba -B build/direct-pc -DCMAKE_POSITION_INDEPENDENT_CODE=ON
cmake --build build/direct-pc --target xgba_pc_core xgba_pc_core_smoke
build/direct-pc/xgba_pc_core_smoke
PYTHONPATH=tools python -m unittest discover -s tests -p 'test_xgba_resident_pc*.py'
```

Native smoke uses an original four-byte ARM loop, synthetic save, real
mCore frames and framebuffer, native RAM CAS, geometry guards, full 128KiB
Flash and exact cold remount. The public pinned API refuses the synthetic
cart; the private internal mount is compiled into the test executable
only. Unit dispatch tests use fictional native-shaped selector states;
they do not substitute for actual selector gameplay. There were no
recoverable exact RR/Ghost candidates in the available workspace after
rollback. Actual donor gameplay, multiple active TARDIS worlds and
Android JNI activity integration are still outstanding. This reusable
direct core API removes the libretro-specific backend dependency but
does not by itself connect to the separate TARDIS coordinator or ship
an APK.
