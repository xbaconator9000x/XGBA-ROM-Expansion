"""Compile production pressure checks against a small controlled allocator.

The test validates bounds, full free-space coverage and cleanup; native
acceptance separately runs this same code against the actual RHH allocator.
"""
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class AllocatorPressureTests(unittest.TestCase):
    def test_production_pressure_rejects_bad_boundaries_and_recovers_full_heap(self):
        guest = (ROOT / "integration/expansion/xgba_expansion_trainer_battle.inc").read_text()
        production = guest.split("static bool32 XgbaExpansionPressureFree", 1)[1].split(
            "/* The original field must remain unlocked", 1)[0]
        code = r'''
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
typedef uint8_t u8;
typedef uint32_t u32;
typedef int bool32;
#define TRUE 1
#define FALSE 0
#define MALLOC_SYSTEM_ID 0xA3A3u
#define XGBA_EXPANSION_PAGE_BYTES 0x4000u
static _Alignas(8) u8 gHeap[0x10000];
#define XGBA_EXPANSION_PAGE (gHeap+0xc000u)
struct MemBlock { u32 magic, size, allocated, pad; struct MemBlock *prev,*next; };
static struct MemBlock *head;
static u32 gen=71, allocations, invalidate_on_alloc;
static struct { u32 lease_owner, pressure_state, pressure_bytes, pressure_blocks,
    pressure_exhausted, pressure_free_restored, pressure_generation, pressure_passes; } gXgbaExpansionProof;
static const struct MemBlock *HeapHead(void) { return head; }
static u32 XgbaExpansionPageGeneration(void) { return gen; }
static u32 XgbaExpansionPageResidentBytes(void) { return 0; }
static const u8 *XgbaExpansionPageData(void) { return NULL; }
static void *AllocUnchecked(u32 size) {
    struct MemBlock *b=head;
    do {
        if (!b->allocated && b->size>=size) {
            /* Producer requests the largest free span, so no split needed. */
            assert(b->size==size);
            b->allocated=1;
            ++allocations;
            if(invalidate_on_alloc) ++gen;
            return b+1;
        }
        b=b->next;
    } while(b!=head);
    return NULL;
}
static void Free(void *ptr) {
    struct MemBlock *b=(struct MemBlock *)ptr-1;
    assert(b->allocated && b->magic==MALLOC_SYSTEM_ID);
    b->allocated=0;
    --allocations;
}
''' + "\nstatic bool32 XgbaExpansionPressureFree" + production + r'''
static struct MemBlock *middle,*last;
static void init(void) {
    memset(gHeap,0,sizeof gHeap);
    memset(XGBA_EXPANSION_PAGE,0xA5,XGBA_EXPANSION_PAGE_BYTES);
    memset(&gXgbaExpansionProof,0,sizeof gXgbaExpansionProof);
    allocations=0;invalidate_on_alloc=0;gen=71;
    head=(struct MemBlock *)gHeap;
    middle=(struct MemBlock *)((u8 *)(head+1)+0x3000);
    last=(struct MemBlock *)((u8 *)(middle+1)+0x5000);
    *head=(struct MemBlock){.magic=MALLOC_SYSTEM_ID,.size=0x3000,.prev=head,.next=middle};
    *middle=(struct MemBlock){.magic=MALLOC_SYSTEM_ID,.size=0x5000,.allocated=1,
        .prev=head,.next=last};
    *last=(struct MemBlock){.magic=MALLOC_SYSTEM_ID,
        .size=(u32)(XGBA_EXPANSION_PAGE-(u8 *)(last+1)),.prev=middle,.next=head};
    memset(middle+1,0xDA,middle->size);
}
int main(void) {
    init();
    u32 total=0,largest=0;
    assert(XgbaExpansionPressureFree(&total,&largest));
    assert(total==head->size+last->size);
    XgbaExpansionBattlePressure();
    assert(gXgbaExpansionProof.pressure_state==2);
    assert(gXgbaExpansionProof.pressure_bytes==total);
    assert(gXgbaExpansionProof.pressure_blocks==2);
    assert(gXgbaExpansionProof.pressure_exhausted==1);
    assert(gXgbaExpansionProof.pressure_free_restored==total);
    assert(!allocations && middle->allocated);
    for(u32 i=0;i<middle->size;i++) assert(((u8 *)(middle+1))[i]==0xDA);
    for(u32 i=0;i<XGBA_EXPANSION_PAGE_BYTES;i++) assert(XGBA_EXPANSION_PAGE[i]==0xA5);
    assert(gXgbaExpansionProof.pressure_passes==1);
    XgbaExpansionBattlePressure();
    assert(gXgbaExpansionProof.pressure_passes==2);
    assert(gXgbaExpansionProof.pressure_state==2 && !allocations);
    /* A subsequent failure must not inherit the earlier successful values. */
    XGBA_EXPANSION_PAGE[7]=0;
    XgbaExpansionBattlePressure();
    assert(gXgbaExpansionProof.pressure_passes==2);
    assert(gXgbaExpansionProof.pressure_state==3 && !gXgbaExpansionProof.pressure_exhausted);
    assert(!gXgbaExpansionProof.pressure_bytes && !gXgbaExpansionProof.pressure_free_restored);
    init(); XGBA_EXPANSION_PAGE[7]=0;
    XgbaExpansionBattlePressure();
    assert(gXgbaExpansionProof.pressure_state==3 && !allocations);
    init(); head->next=(struct MemBlock *)XGBA_EXPANSION_PAGE;
    XgbaExpansionBattlePressure();
    assert(gXgbaExpansionProof.pressure_state==3 && !allocations);
    init();last->size+=4;
    XgbaExpansionBattlePressure();
    assert(gXgbaExpansionProof.pressure_state==3 && !allocations);
    init();invalidate_on_alloc=1;
    XgbaExpansionBattlePressure();
    assert(gXgbaExpansionProof.pressure_state==3 && !allocations);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            src = pathlib.Path(directory) / "pressure.c"
            src.write_text(code)
            binary = src.with_suffix("")
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", str(src),
                            "-o", str(binary)], check=True, capture_output=True, text=True)
            subprocess.run([str(binary)], check=True)

    def test_proof_offsets_and_cumulative_native_gate(self):
        probe = (ROOT / "integration/expansion/xgba_expansion_probe.inc").read_text()
        native = (ROOT / "integration/mgba/xgba_expansion_native.h").read_text()
        acceptance = (ROOT / "tools/xgba_expansion_native_acceptance.py").read_text()
        fields = re.findall(r"volatile u32 (\w+);", re.search(
            r"struct XgbaExpansionProof \{(.*?)\n\};", probe, re.S).group(1))
        for field in ("state", "bytes", "blocks", "exhausted", "free_restored", "generation"):
            offset = int(re.search(r"RHH_PRESSURE_"+field.upper()+r" = (\d+)", native).group(1))
            self.assertEqual(offset, 4*fields.index("pressure_"+field))
        self.assertLess(native.index("PASS_XGBA_RHH_NATIVE_BATTLE_EXIT_REENTRY"),
                        native.index("PASS_XGBA_RHH_NATIVE_BATTLE_ALLOCATOR_PRESSURE"))
        self.assertIn("RHH_RD(RHH_BATTLE_ACTIONS)<=actions", native)
        self.assertIn("RHH_RD(RHH_PRESSURE_STATE)<2u", native)
        self.assertIn("core->busRead8(core,page+i)!=0xA5u", native)
        self.assertIn("len(pressure_tokens) == 2", acceptance)
        self.assertIn('"native_battle_cache_churn_verified": trainer_battle and len(cache_tokens) == 2', acceptance)


if __name__ == "__main__":
    unittest.main()
