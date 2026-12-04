"""Regression for the post-pressure, actual backup-grid map witness.

The unit harness checks the production witness, not native gameplay.
Real connection transitions, map bytes and provider ownership are CI gates.
"""
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class MapChurnTests(unittest.TestCase):
    def test_witness_hashes_loaded_rows_not_border_padding_or_rom_pointer(self):
        field = (ROOT / "integration/expansion/xgba_expansion_fieldmap.inc").read_text()
        observe = field.split("static void XgbaExpansionObserveMap(", 1)[1].split(
            "/* A native RHH BG loader", 1)[0]
        probe = (ROOT / "integration/expansion/xgba_expansion_probe.inc").read_text()
        report = probe.split("bool8 XgbaExpansionMapChurnActive(void)", 1)[1].split(
            "void XgbaExpansionSourceTransfer", 1)[0]
        code = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef uint8_t u8;
typedef uint8_t bool8;
typedef uint16_t u16;
typedef uint32_t u32;
#define MAP_OFFSET 2u
#define MAX_MAP_DATA_SIZE 63u
struct MapLayout { int width, height; const u16 *map; };
struct MapHeader { const struct MapLayout *mapLayout; u16 mapLayoutId; };
static u16 grid[63], rom[6];
static const struct MapLayout layout = {3,2,rom};
static struct { u16 *map; int width; } gBackupMapLayout = {grid,9};
static const struct MapLayout *GetMapLayout(u16 id) { return id==10?&layout:0; }
static struct { u32 pressure_state, page_generation, churn_map_serial,
    churn_map_layout, churn_map_bytes, churn_map_hash, churn_map_external,
    churn_map_generation; } gXgbaExpansionProof;
''' + "\nbool8 XgbaExpansionMapChurnActive(void)" + report + "\nstatic void XgbaExpansionObserveMap(" + observe + r'''
static u32 hash(const u8 *bytes,u32 len) {
    u32 h=2166136261u;
    for (u32 i=0;i<len;++i) h=(h^bytes[i])*16777619u;
    return h;
}
int main(void) {
    const struct MapHeader header={&layout,10};
    const u16 expected[6]={0x1111,0x2222,0x3333,0x4444,0x5555,0x6666};
    memset(grid,0xA5,sizeof grid);
    memcpy(grid+20,expected,6);
    memcpy(grid+29,expected+3,6);
    XgbaExpansionObserveMap(&header,1);
    assert(!gXgbaExpansionProof.churn_map_serial);
    gXgbaExpansionProof.pressure_state=2;
    gXgbaExpansionProof.page_generation=73;
    XgbaExpansionObserveMap(&header,1);
    assert(gXgbaExpansionProof.churn_map_serial==1);
    assert(gXgbaExpansionProof.churn_map_layout==10);
    assert(gXgbaExpansionProof.churn_map_bytes==12);
    assert(gXgbaExpansionProof.churn_map_external==1);
    assert(gXgbaExpansionProof.churn_map_generation==73);
    u32 expected_hash=hash((const u8 *)expected,12);
    assert(gXgbaExpansionProof.churn_map_hash==expected_hash);
    grid[19]^=1; grid[23]^=1;
    ++gXgbaExpansionProof.page_generation;
    XgbaExpansionObserveMap(&header,0);
    assert(gXgbaExpansionProof.churn_map_serial==2);
    assert(gXgbaExpansionProof.churn_map_generation==74);
    assert(gXgbaExpansionProof.churn_map_external==0);
    assert(gXgbaExpansionProof.churn_map_hash==expected_hash);
    grid[30]^=1;
    XgbaExpansionObserveMap(&header,1);
    assert(gXgbaExpansionProof.churn_map_hash!=expected_hash);
    const struct MapHeader unrelated={&layout,17};
    XgbaExpansionObserveMap(&unrelated,1);
    assert(gXgbaExpansionProof.churn_map_serial==3);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            source = pathlib.Path(directory) / "map.c"
            source.write_text(code)
            binary = source.with_suffix("")
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                            str(source), "-o", str(binary)], check=True,
                           capture_output=True, text=True)
            subprocess.run([str(binary)], check=True)

    def test_churn_requires_fresh_actual_witnesses_and_enabled_disabled_parity(self):
        probe = (ROOT / "integration/expansion/xgba_expansion_probe.inc").read_text()
        native = (ROOT / "integration/mgba/xgba_expansion_native.h").read_text()
        acceptance = (ROOT / "tools/xgba_expansion_native_acceptance.py").read_text()
        adapter = (ROOT / "tools/xgba_expansion_source_adapter.py").read_text()
        fields = re.findall(r"volatile u32 (\w+);", re.search(
            r"struct XgbaExpansionProof \{(.*?)\n\};", probe, re.S).group(1))
        for field in ("serial", "layout", "bytes", "hash", "external", "generation"):
            offset = int(re.search(r"RHH_CHURN_"+field.upper()+r" = (\d+)", native).group(1))
            self.assertEqual(offset, 4*fields.index("churn_map_"+field))
        self.assertIn("XgbaExpansionObserveMap(mapHeader, xgbaMapUsed)", adapter)
        start = native.index("PASS_XGBA_RHH_NATIVE_BATTLE_ALLOCATOR_PRESSURE")
        end = native.index("PASS_XGBA_RHH_NATIVE_BATTLE_MAP_CHURN")
        body = native[start:end]
        for invariant in ("hop<8u", "RHH_RD(LIVE_TRANSITIONS)!=transitions+1u",
                          "RHH_RD(RHH_CHURN_SERIAL)<=serial",
                          "RHH_RD(RHH_CHURN_GENERATION)<=generation",
                          "RHH_RD(RHH_CHURN_EXTERNAL)!=(uint32_t)enabled",
                          "xgba_expansion_source_hash(resource,map_id,bytes)",
                          "rhh_dma_hits_range(core,page,16384u)",
                          "core->busRead8(core,page+i)!=0xA5u"):
            self.assertIn(invariant, body)
        self.assertNotIn("busWrite", body)
        self.assertIn('churn_tokens["enabled"][key] != churn_tokens["disabled"][key]', acceptance)
        self.assertIn('"native_battle_map_churn_verified": trainer_battle and len(churn_tokens) == 2',
                      acceptance)
        self.assertIn('"native_battle_cache_churn_verified": trainer_battle and len(cache_tokens) == 2', acceptance)


if __name__ == "__main__":
    unittest.main()
