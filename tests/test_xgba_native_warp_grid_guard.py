"""Test the same bounded map admission predicate compiled into the guest."""
from pathlib import Path
import os, subprocess, tempfile, unittest

ROOT=Path(__file__).resolve().parents[1]


class WarpGridGuard(unittest.TestCase):
    def test_exact_native_stride(self):
        helper=(ROOT/"integration/expansion/xgba_native_warp_grid_guard.inc").read_text()
        code=r'''
#include <stdint.h>
#include <assert.h>
#include <stddef.h>
typedef uint8_t bool8;
typedef uint32_t u32;
enum { MAX_MAP_DATA_SIZE=10240, MAP_OFFSET_W=15, MAP_OFFSET_H=14, TRUE=1, FALSE=0 };
struct MapLayout { int32_t width, height; };
''' +helper+r'''
static int can(int w,int h) {
    const struct MapLayout l={w,h};
    return XgbaNativeWarpGridFits(&l);
}
int main(void) {
    assert(!XgbaNativeWarpGridFits(NULL));
    assert(can(32,203));
    assert(!can(32,204));
    assert(can(25,242));   /* 40 * 256 == maximum */
    assert(!can(25,243));
    assert(can(241,26));   /* 256 * 40 == same maximum */
    assert(!can(242,26));
    assert(can(625,2));    /* 640 * 16 == same maximum */
    assert(!can(626,2));
    assert(!can(INT32_MAX,INT32_MAX));
    assert(!can(-1,10));
    assert(!can(10,0));
}
'''
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"guard.c"; out=p.with_suffix("")
            p.write_text(code)
            subprocess.run([os.getenv("CC","cc"),"-std=c99","-Wall","-Werror",str(p),"-o",str(out)],check=True)
            subprocess.run([str(out)],check=True)


    def test_shared_pack_preflight_before_creating_outputs(self):
        import importlib.util, json
        spec=importlib.util.spec_from_file_location("native_pages",ROOT/"tools/xgba_expansion_map_pages.py")
        pages=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pages)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); layouts=root/"data/layouts"; layouts.mkdir(parents=True)
            row=dict(id="LAYOUT_AUTHORED",layout_version="emerald",blockdata_filepath="map.bin")
            def pack(w,h):
                (layouts/"layouts.json").write_text(json.dumps(dict(layouts=[dict(row,width=w,height=h)])))
                (root/"map.bin").write_bytes(bytes(w*h*2))
                return pages.source_layout(root,"emerald","LAYOUT_AUTHORED")[2]
            self.assertEqual(len(pack(32,203)),12992)
            self.assertEqual(len(pack(25,242)),12100)
            self.assertEqual(len(pack(241,26)),12532)
            with self.assertRaisesRegex(pages.SourceAssetError,"10246 cells.*10240"):
                pack(32,204)
            with self.assertRaisesRegex(pages.SourceAssetError,"split the route"):
                pages.build(root,"emerald","LAYOUT_AUTHORED",root/"not-created")
            self.assertFalse((root/"not-created").exists())
