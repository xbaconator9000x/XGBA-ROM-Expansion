from pathlib import Path
import json
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_porymap_dense_pack import WIDTH,HEIGHT
from xgba_porymap_fixture import MAP,MAP_ID
from xgba_porymap_linked_galleries import generate, gallery_name, gallery_id, WARP_TILE
from xgba_porymap_creator import read_plan, read_registry
from xgba_expansion_map_pages import ROOT_TAG_SHA


class LinkedGalleries(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.project=Path(d.name)
        self.put("data/layouts/layouts.json",{"layouts":[dict(
            id="LAYOUT_CEDAR",name="Cedar",layout_version="emerald",width=13,height=13,
            border_filepath="data/layouts/Cedar/border.bin",blockdata_filepath="data/layouts/Cedar/map.bin")]})
        self.put("data/maps/map_groups.json",{"group_order":["gMapGroup_Cedar"],
                                              "gMapGroup_Cedar":[MAP,"Town"]})
        self.put(f"data/maps/{MAP}/map.json",dict(id=MAP_ID,name=MAP,layout="LAYOUT_CEDAR",
                 map_type="MAP_TYPE_INDOOR",warp_events=[dict(x=6,y=12,elevation=0,dest_map="MAP_TOWN",dest_warp_id="0")]))
        self.put("data/maps/Town/map.json",dict(id="MAP_TOWN",name="Town",layout="LAYOUT_TOWN",
                 warp_events=[dict(x=1,y=1,elevation=0,dest_map=MAP_ID,dest_warp_id="0")]))
        self.bytes("data/event_scripts.s",b"")
        self.bytes("data/layouts/Cedar/border.bin",b"border")
        self.bytes("data/layouts/Cedar/map.bin",b"a"*338)
        with patch("xgba_porymap_linked_galleries.cedar"),patch("xgba_porymap_linked_galleries.add_native_guide"),patch(
                "xgba_porymap_linked_galleries.subprocess.check_output",return_value=ROOT_TAG_SHA):
            generate(self.project,3)

    def put(self,path,value):
        self.bytes(path,json.dumps(value).encode())

    def bytes(self,path,value):
        p=self.project/path
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(value)

    def get(self,path):
        return json.loads((self.project/path).read_text())

    def test_shortcut_and_every_return_are_reciprocal_and_native(self):
        with patch("xgba_porymap_creator.subprocess.check_output",return_value=ROOT_TAG_SHA):
            registry=read_registry(self.project)
        cedar=self.get(f"data/maps/{MAP}/map.json")
        self.assertEqual([x["dest_map"] for x in cedar["warp_events"]],["MAP_TOWN",gallery_id(0),gallery_id(2)])
        for i in range(3):
            plan=read_plan(self.project,gallery_id(i),i+2,(1,i),registry=registry)
            self.assertEqual((plan.width,plan.height,len(plan.grid)),(WIDTH,HEIGHT,WIDTH*HEIGHT*2))
            self.assertEqual(len(plan.ingress),2)
            for x in [39,47]:
                self.assertEqual(struct.unpack_from("<H",plan.grid,2*((HEIGHT-1)*WIDTH+x))[0],WARP_TILE)

    def test_registry_still_rejects_broken_reverse_link(self):
        p=f"data/maps/{gallery_name(1)}/map.json"
        row=self.get(p)
        row["warp_events"][0]["dest_warp_id"]="0"
        self.put(p,row)
        with patch("xgba_porymap_creator.subprocess.check_output",return_value=ROOT_TAG_SHA):
            registry=read_registry(self.project)
        with self.assertRaisesRegex(ValueError,"reciprocal"):
            read_plan(self.project,gallery_id(0),2,(1,0),registry=registry)

    def test_signed_overworld_addresses_fail_closed(self):
        with patch("xgba_porymap_creator.subprocess.check_output",return_value=ROOT_TAG_SHA):
            registry=read_registry(self.project)
        g,n,row=registry[0][gallery_id(1)]
        registry[0][gallery_id(1)]=(g,128,row)
        with self.assertRaisesRegex(ValueError,"signed warp range"):
            read_plan(self.project,gallery_id(1),3,(g,128),registry=registry)
        with self.assertRaisesRegex(ValueError,"return map address.*signed warp range"):
            read_plan(self.project,gallery_id(0),2,(1,0),registry=registry)
        # 127 is the last nonnegative native s8 index, not a guessed 255.
        registry[0][gallery_id(1)]=(g,127,row)
        self.assertEqual(read_plan(self.project,gallery_id(1),3,(g,127),registry=registry).number,127)
