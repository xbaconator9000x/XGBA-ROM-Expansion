"""Exercise the guest's actual post-churn trigger and the host proof contract.

The compiled gate test uses synthetic counters, not native gameplay evidence.
Only genuine enabled and disabled mGBA acceptance can emit the stage-four pass.
"""
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class PostChurnBattleTests(unittest.TestCase):
    def test_guest_requires_eight_transitions_stable_unlocked_town_and_new_movement(self):
        guest = (ROOT / "integration/expansion/xgba_expansion_trainer_battle.inc").read_text()
        gate = guest.split("static bool32 XgbaExpansionChurnReentryReady", 1)[1].split(
            "/* Runs only from the real CB2_Overworld", 1)[0]
        code = r'''
#include <assert.h>
#include <stdint.h>
typedef uint32_t u32;
typedef int bool32;
#define TRUE 1
#define FALSE 0
static u32 sXgbaChurnTransitionBase=2, sXgbaChurnStableFrames;
static struct { u32 live_layout, live_first_layout, live_transitions,
    live_movements, pressure_state, pressure_passes, churn_ready,
    churn_ready_moves; } gXgbaExpansionProof;
''' + "\nstatic bool32 XgbaExpansionChurnReentryReady" + gate + r'''
#define P gXgbaExpansionProof
int main(void) {
    P.live_first_layout=P.live_layout=10;
    P.pressure_state=2; P.pressure_passes=1;
    P.live_transitions=9;  /* only seven since the allocator pass */
    for (u32 i=0;i<100;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(!P.churn_ready);
    P.live_transitions=10;
    P.live_layout=17;    /* route, not the original town */
    for (u32 i=0;i<100;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(!P.churn_ready);
    P.live_layout=10;
    for (u32 i=0;i<100;++i) assert(!XgbaExpansionChurnReentryReady(FALSE));
    assert(!P.churn_ready);
    for (u32 i=0;i<59;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(!P.churn_ready);
    P.live_movements=11;
    assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(P.churn_ready && P.churn_ready_moves==11);
    assert(!XgbaExpansionChurnReentryReady(TRUE));
    P.live_movements=12;
    assert(XgbaExpansionChurnReentryReady(TRUE));
    assert(!XgbaExpansionChurnReentryReady(FALSE) && !P.churn_ready);
    for (u32 i=0;i<60;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(P.churn_ready && P.churn_ready_moves==12);
    P.pressure_state=3;
    ++P.live_movements;
    assert(!XgbaExpansionChurnReentryReady(TRUE) && !P.churn_ready);
    P.pressure_state=2; P.pressure_passes=2;
    for (u32 i=0;i<60;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(!P.churn_ready);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            src = pathlib.Path(directory) / "post_churn.c"
            src.write_text(code)
            binary = src.with_suffix("")
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                            str(src), "-o", str(binary)], check=True,
                           capture_output=True, text=True)
            subprocess.run([str(binary)], check=True)

    def test_resumed_grid_authentication_reads_actual_rows_and_fails_closed(self):
        field = (ROOT / "integration/expansion/xgba_expansion_fieldmap.inc").read_text()
        make_id = field.split("static void XgbaExpansionMakeLayoutId", 1)[1].split(
            "void XgbaExpansionBindMapTilesets", 1)[0]
        audit = field.split("void XgbaExpansionAuthenticateResumedMap", 1)[1].split(
            "/* Observe the actual grid", 1)[0]
        code = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef uint8_t u8, bool8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int32_t s32;
#define TRUE 1
#define FALSE 0
#define MAP_OFFSET 7u
#define MAP_OFFSET_W 15u
#define MAP_OFFSET_H 14u
#define MAX_MAP_DATA_SIZE 20000u
#define XGBA_FIELD_CHUNK 16384u
#define XGBA_FIELD_ID_SIZE 40u
#define WIDTH 100u
#define HEIGHT 90u
#define STRIDE (WIDTH+MAP_OFFSET_W)
static u16 sBackupMapData[MAX_MAP_DATA_SIZE], rom[WIDTH*HEIGHT];
static u16 before[MAX_MAP_DATA_SIZE];
static u8 provider[sizeof rom], page[XGBA_FIELD_CHUNK];
struct MapLayout { s32 width,height; const u16 *map; };
struct MapHeader { const struct MapLayout *mapLayout; u16 mapLayoutId; };
static struct MapLayout layout={WIDTH,HEIGHT,rom};
static const struct MapLayout *sXgbaMapLayout=&layout;
static struct { u16 *map; s32 width,height; } gBackupMapLayout={
    sBackupMapData, STRIDE, HEIGHT+MAP_OFFSET_H
};
static const struct MapLayout *GetMapLayout(u16 id) { return id==10?&layout:NULL; }
static u32 resident, reads, releases, short_page, state, id, bytes, hash, mode;
static u32 XgbaExpansionPageResidentBytes(void) { return resident; }
static u32 XgbaExpansionPageAcquire(const char *name,u32 n) {
    u32 chunk;
    assert(!resident);
    if (!strcmp(name,"rhh.m.000a.00")) chunk=0;
    else { assert(!strcmp(name,"rhh.m.000a.01")); chunk=1; }
    assert(n==(chunk?sizeof rom-XGBA_FIELD_CHUNK:XGBA_FIELD_CHUNK));
    ++reads;
    if (short_page==chunk+1u) return 0;
    memcpy(page,provider+chunk*XGBA_FIELD_CHUNK,n);
    resident=n;
    return n;
}
static const u8 *XgbaExpansionPageData(void) { return resident?page:NULL; }
static void XgbaExpansionPageRelease(void) { assert(resident); resident=0; ++releases; }
static void XgbaExpansionResumedMapReport(u32 s,u32 l,u32 b,u32 h,u32 e) {
    state=s; id=l; bytes=b; hash=h; mode=e;
}
''' + "\nstatic void XgbaExpansionMakeLayoutId" + make_id + "\nvoid XgbaExpansionAuthenticateResumedMap" + audit + r'''
int main(void) {
    const struct MapHeader header={&layout,10};
    memset(sBackupMapData,0xA5,sizeof sBackupMapData);
    for (u32 i=0;i<WIDTH*HEIGHT;++i) rom[i]=(u16)(i*31u);
    memcpy(provider,rom,sizeof rom);
    for (u32 y=0;y<HEIGHT;++y)
        memcpy(sBackupMapData+(y+MAP_OFFSET)*STRIDE+MAP_OFFSET,rom+y*WIDTH,WIDTH*2u);
    memcpy(before,sBackupMapData,sizeof before);
    u32 expected=2166136261u;
    for (u32 i=0;i<sizeof rom;++i) expected=(expected^provider[i])*16777619u;
    XgbaExpansionAuthenticateResumedMap(&header,TRUE);
    assert(state==2 && id==10 && bytes==sizeof rom && hash==expected && mode==1);
    assert(reads==2 && releases==2 && !resident && !memcmp(before,sBackupMapData,sizeof before));
    XgbaExpansionAuthenticateResumedMap(&header,FALSE);
    assert(state==2 && hash==expected && mode==0 && reads==2 && releases==2);
    /* Interior corruption cannot be hidden by the earlier map-load witness. */
    u16 *cell=sBackupMapData+(MAP_OFFSET+HEIGHT-1u)*STRIDE+MAP_OFFSET;
    *cell^=1u;
    XgbaExpansionAuthenticateResumedMap(&header,TRUE);
    assert(state==3 && hash!=expected && !resident && *cell!=rom[(HEIGHT-1u)*WIDTH]);
    XgbaExpansionAuthenticateResumedMap(&header,FALSE);
    assert(state==3);
    *cell^=1u;
    /* A corrupted external source or missing short final page is fatal. */
    provider[sizeof rom-1]^=1u;
    XgbaExpansionAuthenticateResumedMap(&header,TRUE);
    assert(state==3 && !resident && hash==expected);
    provider[sizeof rom-1]^=1u;
    short_page=2;
    XgbaExpansionAuthenticateResumedMap(&header,TRUE);
    assert(state==3 && bytes==XGBA_FIELD_CHUNK && !resident);
    short_page=0;
    /* Reject bad geometry and preserve another owner's live page. */
    u32 read_count=reads;
    --gBackupMapLayout.height;
    XgbaExpansionAuthenticateResumedMap(&header,TRUE);
    assert(state==3 && reads==read_count);
    ++gBackupMapLayout.height;
    resident=12u;
    XgbaExpansionAuthenticateResumedMap(&header,TRUE);
    assert(state==3 && reads==read_count && resident==12u);
    resident=0;
    XgbaExpansionAuthenticateResumedMap(&header,TRUE);
    assert(state==2 && hash==expected && !memcmp(before,sBackupMapData,sizeof before));
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            src = pathlib.Path(directory) / "resume.c"
            src.write_text(code)
            binary = src.with_suffix("")
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                            str(src), "-o", str(binary)], check=True)
            subprocess.run([str(binary)], check=True)

    def test_native_requires_fresh_resource_loads_victory_and_second_heap_pass(self):
        native = (ROOT / "integration/mgba/xgba_expansion_native.h").read_text()
        probe = (ROOT / "integration/expansion/xgba_expansion_probe.inc").read_text()
        acceptance = (ROOT / "tools/xgba_expansion_native_acceptance.py").read_text()
        fields = re.findall(r"volatile u32 (\w+);", re.search(
            r"struct XgbaExpansionProof \{(.*?)\n\};", probe, re.S).group(1))
        for field in ("pressure_passes", "churn_ready", "churn_ready_moves",
                      "resume_map_state", "resume_map_layout", "resume_map_bytes",
                      "resume_map_hash", "resume_map_external", "resume_map_generation"):
            offset = int(re.search("RHH_"+field.upper()+r" = (\d+)", native).group(1))
            self.assertEqual(offset, 4*fields.index(field))
        start = native.index("PASS_XGBA_RHH_NATIVE_BATTLE_MAP_CHURN")
        end = native.index("PASS_XGBA_RHH_NATIVE_BATTLE_CACHE_CHURN")
        body = native[start:end]
        for invariant in ("RHH_RD(RHH_CHURN_READY_MOVES)!=RHH_RD(LIVE_MOVES)",
                          "rhh_reentry_trainer_ready(core,probe,churn_attempts,3u)",
                          "RHH_RD(RHH_TRAINER_GENERATION)<=churn_generation",
                          "rhh_reentry_pokemon_ready(core,probe,mon_churn[0][M_ATT],mon_churn[1][M_ATT],3u)",
                          "now[M_TRG]<=churn_generation", "now[M_FBC]<=prior[M_FBC]",
                          "xgba_expansion_vram_hash(core,mon3[1][M_TILE])",
                          "RHH_RD(RHH_BATTLE_ACTIONS)<=churn_actions",
                          "RHH_RD(RHH_BATTLE_PLAYER_PP)>=pp3", "RHH_RD(RHH_PRESSURE_PASSES)!=2u",
                          "RHH_RD(RHH_PRESSURE_FREE_RESTORED)!=RHH_RD(RHH_PRESSURE_BYTES)",
                          "RHH_RD(RHH_CHURN_HASH)!=map_hash[1]",
                          "RHH_RD(RHH_RESUME_MAP_STATE)!=2u",
                          "RHH_RD(RHH_RESUME_MAP_HASH)!=map_hash[1]",
                          "RHH_RD(RHH_RESUME_MAP_BYTES)!=churn_bytes",
                          "RHH_RD(RHH_RESUME_MAP_EXTERNAL)!=(uint32_t)enabled",
                          "RHH_RD(RHH_RESUME_MAP_GENERATION)<=battle_generation3",
                          "RHH_RD(RHH_CHURN_SERIAL)!=churn_serial",
                          "RHH_RD(LIVE_TRANSITIONS)!=churn_transitions",
                          "device->successful_reads<=battle_reads3",
                          "rhh_dma_hits_range(core,page,16384u)",
                          "core->busRead8(core,page+i)!=0xA5u"):
            self.assertIn(invariant, body)
        self.assertNotIn("busWrite", body)
        self.assertIn("resumed_map_audited=1", acceptance)
        self.assertIn('"native_battle_cache_churn_verified": trainer_battle and len(cache_tokens) == 2',
                      acceptance)
        self.assertIn('cache_tokens["enabled"][key] != cache_tokens["disabled"][key]', acceptance)

    def test_graphics_lease_accounting_and_quiescent_gate(self):
        native = (ROOT / "integration/mgba/xgba_expansion_native.h").read_text()
        probe = (ROOT / "integration/expansion/xgba_expansion_probe.inc").read_text()
        field = (ROOT / "integration/expansion/xgba_expansion_fieldmap.inc").read_text()
        acceptance = (ROOT / "tools/xgba_expansion_native_acceptance.py").read_text()
        fields = re.findall(r"volatile u32 (\w+);", re.search(
            r"struct XgbaExpansionProof \{(.*?)\n\};", probe, re.S).group(1))
        for name in ("gfx_lease_granted", "gfx_lease_released", "gfx_lease_pending",
                     "gfx_lease_refused"):
            short = name.replace("_lease", "").upper()
            offset = int(re.search("RHH_" + short + r" = (\d+)", native).group(1))
            self.assertEqual(offset, 4 * fields.index(name))
        end = int(re.search(r"RHH_TRAINER_PROOF_END = (\d+)", native).group(1))
        self.assertEqual(end, 4 * len(fields))
        self.assertIn(f"({end} if trainer_battle else 28)", acceptance)
        self.assertEqual(field.count("XgbaExpansionGraphicsLeaseEvent(1u)"), 1)
        self.assertEqual(field.count("XgbaExpansionGraphicsLeaseEvent(2u)"), 1)
        self.assertEqual(field.count("XgbaExpansionGraphicsLeaseEvent(3u)"), 1)
        for fragment in ("stale lease generation", "graphics lease accounting is inconsistent",
                         "PASS_XGBA_RHH_NATIVE_LIFECYCLE_QUIESCENT",
                         "xgba_expansion_native_outstanding(core,probe,target,enabled)"):
            self.assertIn(fragment, native)
        self.assertIn("gfx_pending=0", acceptance)
        self.assertIn('"native_lifecycle_quiescent_verified"', acceptance)


if __name__ == "__main__":
    unittest.main()
