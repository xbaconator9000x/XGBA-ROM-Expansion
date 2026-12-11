# XGBA — Expanding GBA game resources

XGBA is an experimental project exploring how Game Boy Advance games can access substantially more content than fits inside a conventional cartridge ROM.

The approach is to let an **XGBA-enabled game** request additional maps, graphics, scripts and other resources from external files through a **modified emulator**. The game still runs its original GBA engine and uses its actual working memory. The extra storage is not a larger block of directly addressable GBA ROM or RAM.

My longer-term aim is to make this usable for ROM hacking: not just custom-built demonstrations, but eventually a repeatable expansion process for supported vanilla games and already modified ROMs, with editor and emulator integration.

## Status: a playable three-world round trip

**Same-map trainer draft:** Bryan and Kim can both be battled on the same
imported Route 35 in the native Emerald engine. Beating Kim leaves Bryan
available. Both source portraits match the live graphics and palette; a
fresh Continue retains their independent defeat flags, Sajadi's flag, the
TM, and the post-battle party. The lowest sampled heap was **2,892 bytes**
in Kim's battle, so this is a working fixture, not a safe scaling budget.
See the [same-map proof and limits](docs/XGBA_THREE_WORLD_NATIVE_JOURNEY.md#same-map-trainer-proof).

**Shared-trainer draft:** The original Heart & Soul gatehouse now connects
Goldenrod and Route 35 in both directions. The native mGBA journey beats
both Sajadi and Bird Keeper Bryan using one shared trainer path, returns
to Littleroot, and preserves both defeat flags and the TM after a fresh
Continue. Bryan's original portrait and palette are verified against the
target's live sprite memory. See the [fixture and coverage notes](docs/XGBA_THREE_WORLD_NATIVE_JOURNEY.md#shared-trainer-route-35-proof).


**Verified on 11 December 2026 in patched mGBA:** Start in Emerald's Littleroot Town, Fly to the original Team Rocket Edition Burned Tower, claim the exorcist's Will-O-Wisp TM, Fly to Heart & Soul's Goldenrod City, speak to the original Youngster, then Fly back to Littleroot. The battle-enabled run also defeats Firebreather Sajadi in Burned Tower before leaving for Goldenrod. These are native game inputs and screens, not a separate map viewer. Both foreign maps and NPC art are loaded from external resource packs.

The stock Emerald Save menu wrote the result to Flash. Continue in a fresh emulator process recovered the original party bytes, the TM and its claim flag. Returning to the exorcist after restart refused a second reward. The battle-enabled run also recovered the native trainer defeat flag and exact post-battle party bytes. With the expansion pack disabled, Fly refused before the first foreign warp.

This is one playable route in a single Emerald-based engine, **not three full campaigns or interchangeable saves**. Fly uses temporary destination slots. The exorcist's original dialogue says TM72; the Emerald adapter awards Will-O-Wisp in its own TM51 slot. Sajadi's original party species and levels, overworld art, portrait and dialogue are bound to the pinned source; movesets and battle rules use the Emerald engine. Broader event support and stock hardware compatibility are not demonstrated.

- [Three-world integration and reproduction notes](docs/XGBA_THREE_WORLD_NATIVE_JOURNEY.md) · [verified source revision](https://github.com/xbaconator9000x/XGBA-ROM-Expansion/commit/032c3aedcff454618953d561203f4ac5cebe422e)
- [Separate RHH compatibility draft PR #126](https://github.com/xbaconator9000x/XGBA-ROM-Expansion/pull/126): the native mGBA acceptance lane verified Emerald, FireRed and LeafGreen, including save and cold Continue. That does not make the three-world route playable in FireRed or LeafGreen.

## What XGBA is

A GBA cartridge ROM has a limited CPU-visible address range. XGBA separates **where resources are stored** from **where a running game needs them in memory**.

The current prototype uses these components:

1. **A patched GBA game**, built or instrumented to request a resource by ID at specific points in its existing engine.
2. **A modified mGBA emulator** that handles those requests and retrieves data from external resource packages (sidecars).
3. **Source and integrity checks**, including original-ROM identity, resource identifiers and SHA-256 hashes, before the host supplies data.
4. **Bounded transfers**, typically using 16 KiB resource pages and carefully managed EWRAM lifetimes. Graphics ultimately reach normal GBA VRAM through real game-engine code.

```text
GBA game (real FireRed / Emerald engine)
                |
        Resource request
                |
      Modified mGBA provider
                |
   External integrity-checked files
                |
     Bounded transfer into RAM
                |
  Native game loaders / RAM / VRAM
```

The emulator provides additional *storage access*. It does not remove the GBA's CPU, graphics, memory-bandwidth or game-engine constraints. It also requires deliberate support from the game and emulator; a normal `.gba` file in an unmodified emulator does not acquire this functionality by itself.

## Why I started it

The normal approach to making a larger GBA game is to fit everything into the available cartridge space, repoint data, optimise assets, replace content or build around the engine's limits. Those techniques work, but space management becomes a substantial part of development as a project grows.

Other approaches address parts of this problem. Larger 64 MiB ROM configurations and banking can increase or rearrange cartridge storage, while multicarts can hold several games. Neither is automatically a way for **one running game** to request an arbitrary, source-verified resource collection outside its cartridge image, or to share a coherent world and save state across multiple games.

XGBA is an experiment in that latter model. I want storage capacity to become less of a constraint on the *scope* of a project, without ignoring the real hardware and engine limits that remain.

Pokémon is a useful proving ground: multiple regions mean extensive map data, tilesets, NPCs, events, species, music and progression state. A nine-region game is an ambitious possible application, **not a feature XGBA can currently deliver**.

## What we have demonstrated

The project has progressed beyond storage-format tests. Several stages have been executed in real, source-built FireRed or Emerald running under a pinned, modified native mGBA build.

| Area | Demonstrated result | Important boundary |
| --- | --- | --- |
| **External graphics** | Actual FireRed game code retrieved a validated resource stored beyond the usual 32 MiB cartridge window and loaded it into OBJ VRAM. | The result requires patched game and emulator code. |
| **Engine integration** | Emerald source-built map, tileset, object-graphics and battle tests exercise bounded resource loading, allocator pressure, DMA/VRAM lifetimes and map transitions. | These are controlled integrations, not a complete foreign game. |
| **Persistence** | A stock Emerald Flash save retained the party, one foreign NPC reward and its claim flag across a fresh mGBA process. | One Emerald save for this route; not cross-ROM save compatibility. |
| **Original game data** | The private intake for Emerald, Team Rocket Edition 3.06 and Heart & Soul 2.0.6 preserves source-qualified map identities, NPCs, warps and other event records. | Source data preservation is not the same as executable compatibility. |
| **Foreign graphics integration** | Original Burned Tower and Goldenrod map geometry, tilesets and the two NPCs are visible in live Emerald gameplay. | Other NPCs, animation callbacks and field behaviours are not covered. |

The original three-game inventory currently contains **2,856 populated maps, 17,089 NPC/object placements, 7,146 warps, 2,340 coordinate events and 4,697 background interactions**. Those counts describe source records collected and preserved, not content that has all been made playable.

### Selected evidence

- [R6: original FireRed external graphics and OBJ VRAM verification](https://github.com/xbaconator9000x/XGBA-ROM-Expansion/actions/runs/42940797581).
- [R40: original Emerald interpreter and Flash cold-restart test](docs/R40_REAL_EMERALD_EXTERNAL_EVENT_FLASH.md).
- [R42: authored external events running through actual Emerald gameplay systems](docs/R42_NATIVE_TWO_SOURCE_IN_GAME_MECHANICS.md).
- [R45: private original assets from three games rendered in a native mGBA map viewer](docs/R45_ACTUAL_THREE_ORIGINAL_ROM_NATIVE_MAP_EXECUTION.md). This was **not** a three-game overworld.
- [R51–R62: historical original-Emerald integration and Rocket intake](https://github.com/xbaconator9000x/XGBA-ROM-Expansion/pull/123).

The more detailed development record is retained in the [historical README archive](docs/archive/README_PRE_REWRITE_2026-11-14.md), with individual engineering reports under [docs](docs/).

### What the map 2 battle tested

Burned Tower now has a real trainer encounter on the three-world draft: enter through Fly, use the gift event, find and defeat Sajadi, return to the room, then continue through Goldenrod and save in Littleroot. The trainer portrait and palette matched the original Rocket Edition data in live GBA sprite memory. A fresh emulator Continue kept the trainer defeat flag, Gift TM and post-battle party.

The private sign-off run also loses that first battle, blacks out in Petalburg,
keeps the TM, flies back and wins the rematch. After saving, a fresh Continue
can talk to the defeated trainer without starting another fight. A separate
boot with the portrait page deliberately absent refuses travel without
changing any bytes of the known-good Flash save. The encounter uses the native
indoor battle arena; the original 37-frame black hold is comparable to the
target's 35 frames, so timing was not shortened.

The battle-enabled build links 93.6% of stock main work RAM (EWRAM). In this single battle, the smallest observed free heap was **8,252 bytes**, all in one block, with the external page reserve kept separate. That does not establish capacity for larger battles or more simultaneous assets. The next route-scale work (including Goldenrod's gatehouse and Route 35) remains separate from this verified encounter.

## What this could mean for ROM hacking

If we can turn the architecture into reliable tools, there are several practical implications for the community.

- **Larger playable projects.** Maps, graphics, dialogue and other resources could be stored outside the cartridge and loaded when needed. Projects would still need to respect game-engine and working-memory limits.
- **Multi-region and multi-source development.** A game could eventually draw from substantially larger collections of world data, with explicit identifiers to prevent maps, scripts or other records from different sources colliding.
- **Less destructive content management.** Instead of routinely removing or replacing assets to make space, compatible projects could manage additional resources as separate packages.
- **Better workflows for creators.** ROM editors, build pipelines and emulators could eventually support these packages directly, making the process more accessible than hand-editing engine code and pointers.

I don't think the interesting result here is merely a bigger ROM file. It's the prospect of a **game accessing a larger body of content during gameplay**, with the emulator handling storage and the engine loading what it needs.

XGBA isn't necessarily the first exploration of expanded GBA storage or emulator-side extensions, and it doesn't supersede cartridge banking, multi-ROM collections or other approaches. The intended contribution is a validated, reusable path for **game-initiated external resources**, particularly for existing GBA engines and ROM-hacking workflows.

## Future plans

Development is currently organised around four connected goals.

**1. Finish executable three-ROM integration.** Complete original Rocket and Johto graphics and animations, on-screen NPC loading as the player moves, native Fly/warp transitions, original script and event compatibility, battles, source-scoped state, and Flash save/recovery. Verify it in the real Emerald engine with emulator traces and actual gameplay captures.

**2. Generalise the expansion system.** Move beyond the current test maps and resource types. Improve paging, prefetching, decompression, DMA ownership, cache eviction, resource lifetimes, integrity recovery and performance under sustained gameplay. Investigate what engine structures must change to support very large maps and resource catalogues.

**3. Support already modified ROMs.** Explore compatibility-aware patching of supported FireRed/Emerald derivatives and existing hacks. This needs executable/version detection, pointer and patch-conflict analysis, rollback and tests; it cannot safely be assumed to work for every ROM.

**4. Integrate with the tools people already use.** Provide editor, build-tool and emulator support for importing, organising, expanding and exporting external resources. The longer-term goal is a straightforward patch-and-edit workflow, rather than a custom engineering exercise for each game.

Additional work on **extended EWRAM/IWRAM/VRAM capabilities** is being investigated separately. That is a different problem from storage expansion, and any emulator-assisted memory changes will require their own hardware-compatibility and performance evidence. See the [memory policy and architecture notes](docs/xgba-memory-virtualization-policy.md).

## Current limits and project access

XGBA is **experimental**, not a released universal ROM expansion patcher.

- The working system presently depends on **modified mGBA and explicit game-side integration**. Stock emulators and physical GBA hardware are not established targets for these external resource packs.
- The amount of content stored externally may grow far beyond a normal ROM image, but **simultaneously usable RAM, VRAM, bandwidth, map structures and engine behaviour are still bounded**. “Indefinite expansion” is a design ambition, not a measured infinite capacity.
- The three-world slice passes; full Team Rocket Edition / Heart & Soul progression, campaign-wide scripting and general imported trainer support remain unproven.
- Private source-ROM processing is used to check original game assets and resource identity. **This public repository does not distribute commercial ROMs or extracted copyrighted graphics and scripts.**

For technical details, start with the [integration architecture](docs/xgba-integration-architecture.md), the [three-ROM acceptance criteria](docs/R47_COMPLETE_THREE_GAME_CONTENT_ACCEPTANCE.md) and the [compatibility draft PR](https://github.com/xbaconator9000x/XGBA-ROM-Expansion/pull/126). See [GitHub Actions](https://github.com/xbaconator9000x/XGBA-ROM-Expansion/actions) for reproducible public tests; private original-ROM validations are identified separately.

For a source-safe example on the earlier original-source intake branch:

```bash
git clone https://github.com/xbaconator9000x/XGBA-ROM-Expansion.git
cd XGBA-ROM-Expansion
git switch integration/r51-original-three-world-grid-native-20261113
PYTHONPATH=tools:tests python3 -m unittest test_xgba_r62_private_original_provider_bundle -v
```

This test uses authored fixtures; it does not require or include copyrighted game ROMs.

**AI disclosure:** I use AI assistance for implementation, testing, research and documentation. The work is evaluated through source inspection and reproducible tests. I distinguish between verified native game execution, authored test data, source-data imports and functionality that has not yet been implemented.
