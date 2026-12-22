"""Tests for reviewed linked template routing, measurement and safety gates."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import xgba_creator
import xgba_porymap_auto_spill as builder
from xgba_creator_bundle import verify_bundle

class Preexternalized(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.project=self.root/"author"
        self.project.mkdir()
        self.snapshot=self.root/"snapshot"
        self.snapshot.mkdir()
        self.output=self.root/"bundle"
        self.grids=[builder.Grid(i, f"MAP_XGBA_GRID_{i}", f"grid{i}.bin",
                                 2,2,bytes([i])*8) for i in (1,2)]

    def test_same_snapshot_measures_real_resident_then_external(self):
        calls=[]
        @contextlib.contextmanager
        def snapshot(root):
            self.assertEqual(root,self.project)
            yield self.snapshot, lambda: calls.append("unchanged")
        def compile_(project,grids,spill,jobs,cold,secondary):
            self.assertEqual(project,self.snapshot)
            self.assertEqual(grids,self.grids)
            self.assertTrue(cold)
            calls.append(list(spill))
            # Two actual links are represented by distinct measurements;
            # neither is derived from source-grid lengths or ROM padding.
            return 510 if not spill else 484
        def emit(project,output,fixed,resident,spill,final,predicted,secondary,**kwargs):
            self.assertEqual((project,output,fixed,resident,spill,final,predicted,secondary),
                             (self.snapshot,self.output,484,[],self.grids,484,484,()))
            self.assertEqual(kwargs,{"placement":"pre-externalized-reviewed-grids","actual_resident":510})
            self.assertEqual(calls,[[],self.grids,"unchanged"])
            return {"ok":True}
        with patch.object(builder,"creator_snapshot",side_effect=snapshot), \
             patch.object(builder,"discover",return_value=self.grids), \
             patch.object(builder,"reviewed_preexternalize") as review, \
             patch("xgba_porymap_room_art.lower",return_value={}), \
             patch.object(builder,"compile_cart",side_effect=compile_), \
             patch.object(builder,"emit",side_effect=emit):
            result=builder.build_bundle(self.project,self.output,cold_recovery=True,
                    preexternalize_grids=True,measure_resident=True)
            self.assertEqual(result,{"ok":True})
            review.assert_called_once_with(self.snapshot,self.grids)

    def test_unsupported_scope_and_missing_recovery_rejected(self):
        with self.assertRaisesRegex(ValueError,"linked MAP_XGBA"):
            builder.reviewed_preexternalize(self.project,[
                builder.Grid(1,None,"unbound.bin",2,2,b"abcdefgh")])
        with self.assertRaisesRegex(ValueError,"cold Continue"):
            builder.build_bundle(self.project,self.output,preexternalize_grids=True)
        with self.assertRaisesRegex(ValueError,"requires pre-externalized"):
            builder.build_bundle(self.project,self.output,measure_resident=True)

    def test_preexternalized_stats_use_measured_elf_and_pack_refuses_corruption(self):
        cart=b"ROM!"*16
        (self.snapshot/"pokeemerald.gba").write_bytes(cart)
        r=builder.emit(self.snapshot,self.output,60,[],self.grids,60,60,
                       placement="pre-externalized-reviewed-grids",actual_resident=91)
        self.assertEqual(r["measured_all_resident_linked_bytes"],91)
        self.assertEqual(r["measured_free_space_gain_bytes"],31)
        self.assertEqual(r["measured_external_free_bytes"],builder.WINDOW-60)
        self.assertEqual(r["would_be_linked_bytes_without_any_spill"],91)
        self.assertEqual(verify_bundle(self.output).grid_count,2)
        pack=self.output/"creator-grid.bin"
        raw=pack.read_bytes()
        pack.unlink()
        with self.assertRaisesRegex(ValueError,"missing"):
            verify_bundle(self.output)
        pack.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        with self.assertRaisesRegex(ValueError,"differs"):
            verify_bundle(self.output)
        pack.write_bytes(raw)
        self.assertEqual(verify_bundle(self.output).external_bytes,16)

    def test_direct_pointer_code_and_skipped_layout_fail_closed(self):
        old={"layouts":[{"id":"ORIGINAL"}]}
        new={"layouts":old["layouts"]+[{"id":"GRID1"},{"id":"GRID2"}]}
        registry={grid.map_id:(0,i,{"name":f"Grid{i}"}) for i,grid in enumerate(self.grids)}
        with patch.object(builder,"read",return_value=new), \
             patch.object(builder.subprocess,"check_output",return_value=json.dumps(old).encode()), \
             patch.object(builder,"read_registry",return_value=(registry,)), \
             patch.object(builder,"changed_paths",return_value={"src/new_direct_reader.c"}):
            with self.assertRaisesRegex(ValueError,"unreviewed code/script change"):
                builder.reviewed_preexternalize(self.project,self.grids)
        extra={"layouts":new["layouts"]+[{"id":"UNREVIEWED"}]}
        with patch.object(builder,"read",return_value=extra), \
             patch.object(builder.subprocess,"check_output",return_value=json.dumps(old).encode()):
            with self.assertRaisesRegex(ValueError,"unsupported appended layout"):
                builder.reviewed_preexternalize(self.project,self.grids)

    def test_measure_alone_is_clear_error(self):
        with patch.object(xgba_creator,"preflight"), contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(xgba_creator.main(["build",str(self.project),str(self.output),
                  "--measure-resident"]),1)
            self.assertIn("requires pre-externalized",err.getvalue())

    def test_cli_places_and_measures_without_changing_default(self):
        stats={"spilled_grid_count":2,"measured_post_spill_bytes":484,
               "measured_free_space_gain_bytes":26,"measured_external_free_bytes":builder.WINDOW-484}
        with patch.object(xgba_creator,"preflight"), \
             patch("xgba_porymap_auto_spill.build_bundle",return_value=stats) as wrapped, \
             contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(xgba_creator.main(["build",str(self.project),str(self.output),
                  "--pre-externalize-grids","--measure-resident"]),0)
            self.assertEqual(wrapped.call_args.kwargs["preexternalize_grids"],True)
            self.assertEqual(wrapped.call_args.kwargs["measure_resident"],True)
            self.assertIn("Measured ROM space gained: 26 bytes",out.getvalue())

if __name__=="__main__":
    unittest.main()
