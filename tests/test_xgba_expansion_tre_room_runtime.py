from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest


class TreRuntimeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "C compiler unavailable")
    def test_stage_rejects_missing_data_and_is_bounded_by_destination(self):
        runtime = Path(__file__).resolve().parents[1] / "integration/expansion/xgba_tre_room_runtime.inc"
        src = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stddef.h>
typedef uint8_t u8;
typedef uint8_t bool8;
typedef uint16_t u16;
typedef uint32_t u32;
#define TRUE 1
#define FALSE 0
#define EWRAM_DATA
#define ALIGNED(x) __attribute__((aligned(x)))
#define XGBA_EXPANSION_PAGE_CAPACITY 16384u
static u16 page[8192];
static int resident, broken, bad_index;
static u32 XgbaExpansionPageAcquire(const char *id, u32 size) {
    assert(!resident && size <= sizeof(page));
    if (broken && strstr(id, "secondary")) return 0;
    memset(page, 0, sizeof(page));
    if (strstr(id, "layers")) page[1] = 0x43ff;
    if (strstr(id, "map") && bad_index) page[1] = 64;
    resident = 1;
    return size;
}
static void XgbaExpansionPageRelease(void) { resident = 0; }
static const u8 *XgbaExpansionPageData(void) { return resident ? (const u8 *)page : NULL; }
#define CpuCopy16(src,dst,n) memcpy(dst,src,n)
#include "RUNTIME"
int main(void) {
    assert(!XgbaTreRoomGrid());
    assert(XgbaTreRoomStage(0, 42) && !resident);
    assert(XgbaTreRoomBgWords(0, 42, 0)[1] == 0x43ff);
    assert(!XgbaTreRoomBgWords(0, 43, 0));
    assert(!XgbaTreRoomBgWords(0, 42, 64));
    assert(XgbaTreRoomNpcArt() && XgbaTreRoomPalette() && XgbaTreRoomBorder());
    broken = 1;
    assert(!XgbaTreRoomStage(0, 42) && !XgbaTreRoomGrid() && !resident);
    broken = 0;
    bad_index = 1;
    assert(!XgbaTreRoomStage(0, 42) && !XgbaTreRoomBgWords(0, 42, 0));
    bad_index = 0;
    assert(XgbaTreRoomStage(0, 42));
    XgbaTreRoomReset();
    assert(!XgbaTreRoomBorder() && !XgbaTreRoomPalette());
}
'''.replace("RUNTIME", runtime.as_posix())
        with TemporaryDirectory() as work:
            source = Path(work) / "probe.c"
            output = Path(work) / "probe"
            source.write_text(src)
            subprocess.run(["cc", "-std=c99", "-Werror", "-Wall", "-Wextra", str(source), "-o", str(output)], check=True)
            subprocess.run([str(output)], check=True)
