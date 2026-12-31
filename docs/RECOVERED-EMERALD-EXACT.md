# Emerald Expansion exact historical runtime recovery

The seventh native visual cartridge was reconstructed from the pinned
Expansion 1.17.2 source, commit
`79dd436920845ebc145577649de624f65298c209`, user-authorized local inputs,
and the existing reviewed TARDIS installation, tall-art, direct-menu, walk
and avatar recipes. The source tree was verified against all 30,216 pinned
Git blobs (20,277 byte-exact, 9,939 standard CRLF checkout normalization).
All 2,077 sound tree files matched their pinned object hashes; 2,042 came
from already authorized local source, including every actual MIDI track.
The remaining 35 were non-musical creature cries or engine table/config
files. No protected music was fetched from external sources.

Native compiler: Debian ARM GCC 14.2.1 20241119 (15:14.2.rel1-1), binutils
2.44-3+23+b1, newlib 4.5.0.20241231-1; host libpng 1.6.48-1+deb13u6.

Verified hashes:

- Prepared exact: `ba239f1349cc4ae662aefa5d4340ac2d6b3a32945b9f988a27ece4559486723c`
- Walk exact: `c81006c7c877abcf95b8e52cb6f512bfb6b86fc643117d50f293f353993471d5`
- Avatar exact: `dd9b627a56fc05e48dc7e64026242917f2b6547b88596b1ee46a6f686957e0de`
- Final visual exact: `84e1fc89b84c7b079ee7722352e4a517c7e005910c6470b450f71e3389c3f750`

Two genuine historical R51 save fixtures independently cold-continued at
Littleroot and boarded via native controls, with exact visible native
TARDIS OAM and complete Flash unchanged. First arrival snapshot
`c450c11ccdead4e802e2e9b2ddaeeffc3a3b744396b3f1fe79884e95885e54af`;
projected party snapshot
`ab0449c5f936928f8fa6461945bb3824e6f52de2df047df904120d3d90c17519`.
Projected count 1/native 100-byte record and all 34,144 bytes of PC storage
matched native saved data. All five bag arrays matched decoded values
after the engine's normal re-encryption of quantities on cold load.

Prepared ELF: sSaveSlotLayout ROM offset 0xc9ed28, native gItemsInfo
0x08693770, gSpeciesInfo 0x086dcbc8, gBagPockets 0x02006b84. Native
RAM/opaque offsets: gMain 0x030066d0, gSaveBlock2Ptr 0x030051d0,
gSaveBlock1Ptr 0x030051d4, gPokemonStoragePtr 0x030051d8,
gPartiesCount 0x02031b54, gParties 0x02031b64.
Save bag items 0x560×30, keys 0x5d8×30, balls 0x650×16, machines
0x690×64, berries 0x790×46; 4-byte rows with native quantity XOR key
SB2+0xac. Use each location's current key when comparing read-only data.

The independently compiled pristine stock result
`0ac51c4dfdca983ba1a9d5319d4a0a71409814e47d62e26eef41f79b7533f91e`
does NOT match the separate older clean donor profile pinned at
`3ffb4c299ee30996c2e7fac47310e3c01cea3e18c532ce5e193504a0bf4c60fd`.
Do not conflate these. The exact historical prepared/visual variant above
is a separately witnessed native profile.

Recovery helper `tools/xgba_recover_ee_exact.py` takes local authorized
source, art, H&S donor, preinstalled isolated native compiler and host
development packages, never retrieves protected audio or ROMs. Its
`--prepared` path reproduces all three exact binary patch stages.
Cold mounting/boarding and narrow native admission are separate from
proof of generalized seven-world shared ownership/travel; no active
owner state was mutated in this recovery.
