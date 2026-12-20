#!/usr/bin/env python3
"""Apply the narrowly scoped, opt-in XGBA R7 extension to pinned mGBA sources.

Fail closed on revision/source drift. This patches a *working copy* of mGBA
for building the extended emulator library, never an installed stock mGBA.
mGBA remains MPL-2.0; no source copied into the XGBA repo.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import subprocess

PIN = "fd9dc5c2cbf234365068855851107e762fc6211b"


def patch_once(path: Path, old: str, new: str):
    original = path.read_text(encoding="utf-8")
    if original.count(old) != 1:
        raise RuntimeError(f"BLOCKED: expected exactly one pinned source anchor in {path}")
    path.write_text(original.replace(old, new), encoding="utf-8")


def apply(checkout: Path):
    if not (checkout / ".git").is_dir():
        raise RuntimeError("BLOCKED: real upstream mGBA Git checkout missing")
    actual = subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
    if actual != PIN:
        raise RuntimeError("BLOCKED: pinned mGBA revision mismatch: " + actual)
    diff = subprocess.check_output(
        ["git", "-C", str(checkout), "status", "--porcelain"], text=True)
    if diff.strip():
        raise RuntimeError("BLOCKED: refusing to modify a dirty upstream mGBA checkout")

    header = checkout / "include/mgba/internal/gba/gba.h"
    patch_once(
        header,
        "struct GBA {\n\tstruct mCPUComponent d;",
        "struct XgbaGbaDevice;\n\nstruct GBA {\n"
        "\tstruct mCPUComponent d;\n"
        "\tstruct XgbaGbaDevice* xgbaDevice; /* null when disabled */",
    )
    source = checkout / "src/gba/gba.c"
    patch_once(
        source,
        "static void GBAInit(void* cpu, struct mCPUComponent* component) {\n"
        "\tstruct GBA* gba = (struct GBA*) component;",
        "static void GBAInit(void* cpu, struct mCPUComponent* component) {\n"
        "\tstruct GBA* gba = (struct GBA*) component;\n"
        "\tgba->xgbaDevice = NULL;",
    )
    memory = checkout / "src/gba/memory.c"
    patch_once(
        memory,
        "#include <mgba/internal/gba/memory.h>\n",
        "#include <mgba/internal/gba/memory.h>\n"
        '#include "xgba_mgba_device.h"\n',
    )
    patch_once(
        memory,
        "uint32_t GBALoad32(struct ARMCore* cpu, uint32_t address, int* cycleCounter) {\n"
        "\tstruct GBA* gba = (struct GBA*) cpu->master;",
        "uint32_t GBALoad32(struct ARMCore* cpu, uint32_t address, int* cycleCounter) {\n"
        "\tstruct GBA* gba = (struct GBA*) cpu->master;\n"
        "\tuint32_t xgbaValue = 0;\n"
        "\tif (XgbaDeviceLoad32(gba, address, &xgbaValue)) {\n"
        "\t\tif (cycleCounter) *cycleCounter += 2;\n"
        "\t\treturn xgbaValue;\n"
        "\t}",
    )
    patch_once(
        memory,
        "void GBAStore32(struct ARMCore* cpu, uint32_t address, int32_t value, int* cycleCounter) {\n"
        "\tstruct GBA* gba = (struct GBA*) cpu->master;",
        "void GBAStore32(struct ARMCore* cpu, uint32_t address, int32_t value, int* cycleCounter) {\n"
        "\tstruct GBA* gba = (struct GBA*) cpu->master;\n"
        "\tif (XgbaDeviceStore32(gba, address, (uint32_t)value)) {\n"
        "\t\tif (cycleCounter) ++*cycleCounter;\n"
        "\t\treturn;\n"
        "\t}",
    )
    sdl = checkout / "src/platform/sdl/main.c"
    patch_once(sdl, '#define PORT "sdl"\n',
        '#ifdef XGBA_CREATOR_SDL\n#include "xgba_creator_sdl.h"\n'
        '#define PORT "xgba-creator"\n#else\n#define PORT "sdl"\n#endif\n')
    patch_once(sdl, 'int main(int argc, char** argv) {\n',
        'int main(int argc, char** argv) {\n#ifdef XGBA_CREATOR_SDL\n'
        '\tif (argc == 2 && !strcmp(argv[1], "--xgba-creator-abi")) {\n'
        '\t\tputs("XGBA-CREATOR-SDL-1");\n\t\treturn 0;\n\t}\n#endif\n')
    patch_once(sdl,
        '\tmCoreAutoloadSave(renderer->core);\n\tmArgumentsApplyFileLoads(args, renderer->core);',
        '#ifdef XGBA_CREATOR_SDL\n'
        '\tif (!XgbaCreatorAttach(renderer->core)) {\n'
        '\t\trenderer->core->unloadROM(renderer->core);\n\t\treturn 1;\n\t}\n'
        '\trenderer->core->opts.rewindEnable = false;\n#else\n'
        '\tmCoreAutoloadSave(renderer->core);\n\tmArgumentsApplyFileLoads(args, renderer->core);\n#endif')
    patch_once(sdl, '\treturn didFail;\n}',
        '#ifdef XGBA_CREATOR_SDL\n\tXgbaCreatorDetach(renderer->core);\n#endif\n'
        '\treturn didFail;\n}')
    # SDL2's output points into a locked SDL texture, not malloc storage.
    # At 2x the pinned software renderer otherwise frees it a second time.
    patch_once(checkout / "src/platform/sdl/sw-sdl2.c",
        'void mSDLSWDeinit(struct mSDLRenderer* renderer) {\n'
        '\tif (renderer->ratio > 1) {\n\t\tfree(renderer->outputBuffer);\n\t}\n}',
        'void mSDLSWDeinit(struct mSDLRenderer* renderer) {\n#ifdef XGBA_CREATOR_SDL\n'
        '\t(void)renderer; /* SDL owns the texture buffer. */\n#else\n'
        '\tif (renderer->ratio > 1) {\n\t\tfree(renderer->outputBuffer);\n\t}\n#endif\n}')
    print("PASS R7 patched pinned mGBA core GBA struct/init/Load32/Store32")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    apply(args.checkout)


if __name__ == "__main__":
    main()
