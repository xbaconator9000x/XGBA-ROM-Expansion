import json, tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from unittest.mock import patch
from xgba_porymap_auto_spill import discover, decide, stage_build, ROOT_TAG_SHA, WINDOW, STUB

class ResidentCedarGuide(unittest.TestCase):
    def test_grid_only_spill_and_unsafe_entries_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            def put(name, value):
                f = p / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(value) if not isinstance(value,str) else value)
                return f
            group = {"group_order":["Maps"],"Maps":["LittlerootTown"]}
            put("data/maps/map_groups.json", dict(group, Maps=["LittlerootTown","XgbaCedarRoom"]))
            old = {"id":"LAYOUT_OLD","blockdata_filepath":"old.bin"}
            cedar = dict(id="LAYOUT_CEDAR",width=7,height=7,layout_version="emerald",blockdata_filepath="cedar.bin")
            gallery = dict(cedar,id="LAYOUT_GALLERY",blockdata_filepath="gallery.bin")
            put("data/layouts/layouts.json", {"layouts":[old,cedar,gallery]})
            (p/"cedar.bin").write_bytes(b"\x02\x32"*49)
            (p/"gallery.bin").write_bytes(b"\x03\x32"*49)
            def warp(dst): return dict(x=2,y=5,elevation=0,dest_map=dst,dest_warp_id="0")
            put("data/maps/LittlerootTown/map.json",dict(id="MAP_LITTLEROOT_TOWN",name="LittlerootTown",
                layout="LAYOUT_OLD",warp_events=[warp("MAP_XGBA_CEDAR_ROOM")]))
            guide = dict(x=3,y=3,trainer_type="TRAINER_TYPE_NONE",flag="0",elevation=3,
                movement_range_x=0,movement_range_y=0,movement_type="MOVEMENT_TYPE_FACE_DOWN",
                graphics_id="OBJ_EVENT_GFX_SCIENTIST_1",script="Cedar_Guide")
            row = dict(id="MAP_XGBA_CEDAR_ROOM",name="XgbaCedarRoom",layout="LAYOUT_CEDAR",
                       map_type="MAP_TYPE_INDOOR",warp_events=[warp("MAP_LITTLEROOT_TOWN")],
                       object_events=[guide])
            mf = put("data/maps/XgbaCedarRoom/map.json",row)
            script = "XgbaCedarRoom_MapScripts::\n.byte 0\nCedar_Guide::\nend\n"
            sf = put("data/maps/XgbaCedarRoom/scripts.inc",script)
            def git(args, **kwargs):
                if args[-1] == "HEAD": return ROOT_TAG_SHA
                return json.dumps({"layouts":[old]} if "layouts" in args[-1] else group)
            with patch("xgba_porymap_auto_spill.subprocess.check_output",git):
                self.assertEqual([g.map_id for g in discover(p)],[None])
                grids = discover(p,cedar_native_guide=True)
                resident, spill, _ = decide(grids,WINDOW-1)
                self.assertFalse(resident)
                self.assertIn("MAP_XGBA_CEDAR_ROOM",[g.map_id for g in spill])
                for name in ("fieldmap.c","field_control_avatar.c"): put("src/"+name,"original")
                before = (mf.read_bytes(),sf.read_bytes())
                with patch("xgba_porymap_auto_spill.native_changes",return_value=("field","avatar")):
                    with stage_build(p,grids,spill):
                        self.assertEqual((p/"cedar.bin").read_bytes(),STUB)
                        self.assertEqual(before,(mf.read_bytes(),sf.read_bytes()))
                self.assertEqual((p/"cedar.bin").read_bytes(),b"\x02\x32"*49)
                self.assertEqual(before,(mf.read_bytes(),sf.read_bytes()))
                for bad in (dict(row,connections=[{"map":"MAP_LITTLEROOT_TOWN"}]),
                            dict(row,warp_events=[warp("MAP_DYNAMIC")]),
                            dict(row,coord_events=[{"x":1}])):
                    mf.write_text(json.dumps(bad))
                    self.assertEqual([g.map_id for g in discover(p,cedar_native_guide=True)],[None])
                mf.write_text(json.dumps(row))
                sf.write_text(script.replace(".byte 0",".byte 1"))
                self.assertEqual([g.map_id for g in discover(p,cedar_native_guide=True)],[None])
