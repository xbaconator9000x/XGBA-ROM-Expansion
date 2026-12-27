# Private two-world Android runtime (developer diagnostic)

This is an actual native mGBA/JNI two-world resident diagnostic, separate from the seven-world owner-file preflight application. It accepts only the older reviewed H&S and FireRed cartridge identities; the exact mixed seven-world preflight cartridge set is **not** accepted. This is not a seven-world or shared-party/bag release.

The Android document picker imports your own exact prepared ROMs and optional previously reviewed saves. Raw/unsupported files refuse safely. The same native input predicate checks imported copies and the mount. The common bounded staged-copy helper rejects short/oversized/incorrect inputs without replacing an existing verified copy. Never supplies ROMs, saves, artwork or music. Native gameplay state is disposable and does not overwrite originals; this version still does not export changed saves. It does not require Python or CLI for two-world local routing. A first-time destination is initialized on first travel; returning uses its retained native state. This is not the later uninterrupted native prewarm/warp presentation.

Touch buttons and standard Android controller D-pad, A/B, Start/Select and L1/R1 are mapped to native GBA input. Audio, analogue sticks, device tests and production signing are not included in this checkpoint.

To build, check out upstream mGBA fd9dc5c2cbf234365068855851107e762fc6211b at upstream/mgba and apply integration/mgba/apply_core_patch.py. Use Android SDK 35, NDK 27.2.12479018, CMake 3.22.1, Java 17, and Gradle 8.9. From this directory run `gradle :app:assembleRelease` for the unsigned developer build. The app's package is org.xgba.tardisprivate, distinct from org.xgba.preflight. Do not treat it as install-ready until deliberately signed by the owner.

The host test exercises two authored native cartridges through the actual private_runtime.c shared by JNI, including two native round trips, preserved guest state and wrong input refusal. It does not establish compatibility of additional games or measure Android performance.
