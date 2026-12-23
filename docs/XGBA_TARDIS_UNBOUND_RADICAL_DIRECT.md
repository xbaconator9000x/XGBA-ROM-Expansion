# Native Unbound ↔ Radical Red direct-route witness

The exact Unbound v2.1.1.1 phonebox fixture now uses the same destination menu in Shadow Base (3,3) and Frozen Heights (25,11). It shows six other worlds and Cancel, excludes Borrius, and refuses a destination not armed by the host. The appender preserves all 65 stock menu entries, including the six RAM-backed entries used by native menus. No stock map/art/script data is overwritten; the two injected phonebox script pointers and two original global table references are the only changes outside reviewed padding.

Build against the existing XGBA tools and exact private Unbound return fixture:

```sh
python tools/xgba_tardis_unbound_direct.py unbound-return.gba unbound-direct.gba /path/to/arm-none-eabi-bin
```

Local output SHA256: `b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa`. The Radical Red ROM is the previously documented exact direct menu fixture. Use cloned fictional test Flash; never point this witness at a player's canonical save. Compile `integration/mgba/xgba_tardis_unbound_radical_direct_probe.c` against the existing first-trip helper, resource adapter and patched mGBA static library used for the Ghost Grey/Radical Red direct witness.

Input order:
`probe unbound-direct.gba shadow-test-copy.sav rr-direct.gba rr-test-copy.sav output-directory`.

Use `--diagnostic-frozen` with the separately documented disposable Frozen Heights diagnostic Continue fixture only. The Shadow Base test uses Flash saved through native New Game intro and normal in-game Save; Frozen Heights uses the prior local diagnostic Continue warp and does not demonstrate late story access.

Both exact native probe runs passed: `PASS_NATIVE_UNBOUND_RADICAL_DIRECT`, with `diagnostic_frozen=0` for Shadow Base and `1` for Frozen Heights. The two focused Python checks passed against locally supplied required inputs.

Scope: one process, Unbound outbound route 6, Radical Red inbound route 4, no Johto mounted, actual D-pad/A menu inputs, route taken once, no shared writes, byte-identical source and guest Flash, exact suspended Unbound serialized state and LCD. A native denied Hoenn choice uses no route request. This is not full frontend integration or validation of all links. Retains existing Unbound borrowed graphics slot 234 and Radical Red slot 239; the reviewed static maps don't use them, but dynamic narrative use remains unproven. Do not distribute ROMs, game art or saves.
