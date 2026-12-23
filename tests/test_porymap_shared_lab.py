import contextlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import xgba_porymap_auto_spill as builder
from xgba_porymap_shared_lab import SharedLab, blank_png, blank_for_link
from xgba_porymap_cedar_tiles import SHEET
from xgba_creator_bundle import LAB_MAP, LAB_SLOT, verify_bundle

def chunk(kind, data):
    return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))

def png():
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",128,256,4,3,0,0,0))
            +chunk(b"PLTE",b"\0\0\0\xff\xff\xff")+chunk(b"IDAT",zlib.compress(b"\0"+b"\x11"*64)*256)
            +chunk(b"IEND",b""))

class SharedLabTest(unittest.TestCase):
    def test_stub_is_full_sized_and_restored_on_failure(self):
        raw=png()
        out=blank_png(raw)
        start=out.index(b"IDAT")
        size,=struct.unpack_from(">I",out,start-4)
        self.assertEqual(zlib.decompress(out[start+4:start+4+size]),bytes(65*256))
        self.assertIn(chunk(b"PLTE",b"\0\0\0\xff\xff\xff"),out)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); path=root/SHEET; path.parent.mkdir(parents=True); path.write_bytes(raw)
            with self.assertRaises(RuntimeError):
                with blank_for_link(root):
                    self.assertEqual(path.read_bytes(),out)
                    raise RuntimeError("link failed")
            self.assertEqual(path.read_bytes(),raw)
        with self.assertRaises(ValueError):
            blank_png(raw[:-1])

    def test_one_shared_page_and_wrong_slot_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); project=root/"source";project.mkdir(); (project/"pokeemerald.gba").write_bytes(bytes(128))
            out=root/"bundle"
            sheet=SharedLab(b"x"*16000,(LAB_MAP,))
            builder.emit(project,out,100,[],[],100,100,(sheet,))
            info=verify_bundle(out)
            self.assertEqual((info.secondary_rooms,info.secondary_bytes),( (LAB_MAP,),16000))
            manifest=out/"creator-grid.json"
            obj=json.loads(manifest.read_text());obj["resources"][0]["id"]="rhh.s.003b.00";manifest.write_text(json.dumps(obj))
            with self.assertRaisesRegex(ValueError,"pinned layout"):
                verify_bundle(out)

    def test_builder_measures_resident_then_single_shared_page(self):
        lab=SharedLab(b"x"*16000,(LAB_MAP,"MAP_XGBA_DEMO"))
        grid=builder.Grid(700,"MAP_XGBA_DEMO","grid",2,2,b"12345678")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); project=root/"source";project.mkdir(); out=root/"bundle"
            @contextlib.contextmanager
            def snapshot(_):
                yield project,lambda:None
            with patch.object(builder,"creator_snapshot",side_effect=snapshot),patch.object(builder,"discover",return_value=[grid]), \
                 patch.object(builder,"reviewed_preexternalize"),patch("xgba_porymap_room_art.lower",return_value={}),\
                 patch("xgba_porymap_shared_lab.prepare",return_value=lab),\
                 patch.object(builder,"compile_cart",side_effect=[1000,970,900]) as comp,patch.object(builder,"emit",return_value={"ok":True}) as emit:
                self.assertEqual(builder.build_bundle(project,out,cold_recovery=True,preexternalize_grids=True,
                    measure_resident=True,preexternalize_lab=True),{"ok":True})
                self.assertEqual(comp.call_args_list[0].args[2],[])
                self.assertEqual(comp.call_args_list[2].kwargs,{"shared_lab":lab})
                self.assertEqual(emit.call_args.args[-1],(lab,))
                self.assertEqual(emit.call_args.kwargs["actual_resident"],1000)
                self.assertEqual(emit.call_args.kwargs["grids_only"],970)
            with self.assertRaisesRegex(ValueError,"requires pre-externalized"):
                builder.build_bundle(project,out,preexternalize_lab=True)

    def test_shared_layout_routes_preflight_and_runtime_to_same_page(self):
        # Minimal unique pinned-source anchors; full native integration is a separate gate.
        field="""#include "global.h"
static bool8 XgbaExpansionTryMapCopy(const struct MapLayout *layout)
    InitBackupMapLayoutData(mapLayout->map, mapLayout->width, mapLayout->height);
    InitBackupMapLayoutData(layout->map, layout->width, layout->height);
    XgbaExpansionMakeLayoutId(sXgbaAutoSecondaryId, 's', id);
        const u8 *header = (const u8 *)tileset->tiles;
        u32 size = (u32)header[1] | ((u32)header[2] << 8) | ((u32)header[3] << 16);
        if (header[0] != 0x10u || !size || size > total || (size & 31u))
            return FALSE;
        total = size;
static inline u16 GetBorderBlockAt(int x, int y)"""
        avatar="""static s8 GetWarpEventAtPosition(struct MapHeader *, u16, u16, u8);
            if (warpEvent->elevation == elevation || warpEvent->elevation == ELEVATION_TRANSITION)
                return i;"""
        new,_=builder.native_changes(field,avatar,[700],["123"],shared_lab=SharedLab(b"x"*16000,(LAB_MAP,)))
        self.assertIn("XgbaExpansionMakeLayoutId(sXgbaAutoSecondaryId, 's', 58u)",new)
        self.assertIn("XgbaExpansionMakeLayoutId(base, 's', 58u)",new)
        self.assertIn("layout->secondaryTileset == GetMapLayout(58u)->secondaryTileset",new)
        self.assertIn("tileset == GetMapLayout(58u)->secondaryTileset",new)
        self.assertNotIn("@SECONDARY_SLOT@",new)

if __name__=="__main__":
    unittest.main()
