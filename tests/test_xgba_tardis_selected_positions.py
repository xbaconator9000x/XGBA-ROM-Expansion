import os, sys, unittest, struct, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_tardis_selected_positions import PINS,PLACEMENTS,move

class PlacementTests(unittest.TestCase):
    def test_unknown_rom(self):
        with self.assertRaises(ValueError):move(b"bad","ee")
    def test_selected_coords(self):
        self.assertEqual(PLACEMENTS,{"hns":(23,11),"ee":(2,16),"fr":(20,13)})
    def test_actual_source_cells(self):
        roots={mode:os.getenv("XGBA_PLACE_"+mode.upper()+"_SOURCE") for mode in PINS}
        if not all(roots.values()):self.skipTest("local exact source required")
        maps={"hns":"NewBarkTown_hns","ee":"LittlerootTown","fr":"PalletTown"}
        checks={"hns":{(23,11):0x3000,(23,12):0x3008,(24,12):0x3009},
                "ee":{(2,16):0x3001,(2,17):0x3001,(2,18):0x3001,(1,16):0x3001},
                "fr":{(20,13):0x32ae,(20,14):0x328c,(20,15):0x3296}}
        for mode,m in maps.items():
            p=Path(roots[mode])
            meta=json.loads((p/"data/maps"/m/"map.json").read_text())
            layout=next(x for x in json.loads((p/"data/layouts/layouts.json").read_text())["layouts"] if x.get("id")==meta["layout"])
            data=(p/layout["blockdata_filepath"]).read_bytes()
            for (x,y),expected in checks[mode].items():
                got=struct.unpack_from("<H",data,2*(y*layout["width"]+x))[0]
                self.assertEqual(got,expected)
                self.assertEqual(got>>10&3,0,"blocked native cell")
                self.assertFalse(any((o.get("x"),o.get("y"))==(x,y) for key in ("object_events","warp_events","coord_events","bg_events") for o in meta[key]))
    def test_native_binary_positions(self):
        paths={mode:os.getenv("XGBA_PLACE_"+mode.upper()+"_ROM") for mode in PINS}
        if not all(paths.values()):self.skipTest("local exact private ROM required")
        offsets={"hns":0x11a51d4+9*24+4,"ee":0xdf21b8-12,"fr":0x5bc1ec-12}
        for mode,path in paths.items():
            raw=Path(path).read_bytes();out=move(raw,mode)
            self.assertEqual(len(raw),len(out))
            self.assertEqual(struct.unpack_from("<hh",out,offsets[mode]),PLACEMENTS[mode])
            self.assertEqual(out[:offsets[mode]],raw[:offsets[mode]]) if mode!="hns" else None
            if mode!="hns":self.assertEqual(out[offsets[mode]+4:],raw[offsets[mode]+4:])
            with self.assertRaises(ValueError):move(out,mode)
if __name__=="__main__":unittest.main()
