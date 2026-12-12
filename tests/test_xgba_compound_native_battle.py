import unittest
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_compound_battle import (gba_lz,validate_compound_manifest,PAGE_DIGESTS,ARENA,PREFIX,
                                 STOCK_HASH,SOURCE_HASH,SOURCE,DOUBLE_DIGESTS,PLAYER_BACK,reshow_scratch_first,omit_offline_fixture_link_buffers)


class NativeCompoundContractTests(unittest.TestCase):
    def manifest(self):
        sizes={"party.00":36,"party.01":36,"front.00":2080,"front.01":4128,
               "text.00":256,"portrait.00":2080,
               **{f"arena.0{i}":n for i,(_,n) in enumerate(ARENA)}}
        return {"compound":{"schema":1,"donors":dict(STOCK_HASH,**{
                     "rocket":SOURCE_HASH,"heart-soul":SOURCE.rom_sha256})},
                "pages":[{"id":PREFIX+k,"length":n,"sha256":PAGE_DIGESTS[k]} for k,n in sizes.items()]}

    def test_pinned_pages_and_donors_required(self):
        manifest=self.manifest()
        validate_compound_manifest(manifest)
        manifest["pages"][0]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"pinned donor bytes"):
            validate_compound_manifest(manifest)

    def test_duplicate_pages_fail_closed(self):
        manifest=self.manifest()
        manifest["pages"][1]=manifest["pages"][0]
        with self.assertRaisesRegex(ValueError,"asset set"):
            validate_compound_manifest(manifest)

    def test_unpinned_donor_fails_closed(self):
        manifest=self.manifest()
        manifest["compound"]["donors"]["firered"]="0"*64
        with self.assertRaisesRegex(ValueError,"donor identity"):
            validate_compound_manifest(manifest)

    def test_double_requires_exact_third_roster_and_graphics(self):
        manifest=self.manifest()
        manifest["compound"]["double"]=True
        with self.assertRaisesRegex(ValueError,"asset set"):
            validate_compound_manifest(manifest)
        for name,size in (("party.02",36),("front.02",2080)):
            manifest["pages"].append({"id":PREFIX+name,"length":size,"sha256":DOUBLE_DIGESTS[name]})
        validate_compound_manifest(manifest)
        manifest["pages"][-1]["sha256"]=PAGE_DIGESTS["front.00"]
        with self.assertRaisesRegex(ValueError,"pinned donor bytes"):
            validate_compound_manifest(manifest)

    def test_player_back_requires_doubles_and_three_authentic_distinct_pages(self):
        manifest=self.manifest()
        manifest["compound"]["player_back"]=True
        with self.assertRaisesRegex(ValueError,"backs require doubles"):
            validate_compound_manifest(manifest)
        manifest["compound"]["double"]=True
        for name,size in (("party.02",36),("front.02",2080)):
            manifest["pages"].append({"id":PREFIX+name,"length":size,"sha256":DOUBLE_DIGESTS[name]})
        with self.assertRaisesRegex(ValueError,"asset set"):
            validate_compound_manifest(manifest)
        for i,entry in enumerate(PLAYER_BACK):
            manifest["pages"].append({"id":PREFIX+f"back.0{i}","length":2080,"sha256":entry[-1]})
        validate_compound_manifest(manifest)
        manifest["pages"][-1]["sha256"]=manifest["pages"][-2]["sha256"]
        with self.assertRaisesRegex(ValueError,"pinned donor bytes"):
            validate_compound_manifest(manifest)

    def test_scratch_first_adapter_refuses_drift_and_preserves_arena(self):
        from hashlib import sha256
        from unittest.mock import patch
        text="""        ScanlineEffect_Clear();
        BattleInitBgsAndWindows();
        AllocateBattleGfxResources();
        SetBgAttribute"""
        with self.assertRaisesRegex(ValueError,"pinned verified input"):
            reshow_scratch_first(text)
        digest=sha256(text.encode()).hexdigest()
        with patch("xgba_compound_battle.RESHOW_INPUT_SHA256",digest):
            result=reshow_scratch_first(text)
        arena,ordinary=result.split("else")
        self.assertLess(arena.index("BattleInitBgsAndWindows"),arena.index("AllocateBattleGfxResources"))
        self.assertLess(ordinary.index("AllocateBattleGfxResources"),ordinary.index("BattleInitBgsAndWindows"))

    def test_queue_omission_refuses_drift_and_is_local_specific(self):
        from hashlib import sha256
        from unittest.mock import patch
        text='''#include "window.h"
    gLinkBattleSendBuffer = AllocZeroed(BATTLE_BUFFER_LINK_SIZE);
    gLinkBattleRecvBuffer = AllocZeroed(BATTLE_BUFFER_LINK_SIZE);'''
        with self.assertRaisesRegex(ValueError,"pinned verified input"):
            omit_offline_fixture_link_buffers(text)
        with patch("xgba_compound_battle.LINK_BUFFERS_INPUT_SHA256",sha256(text.encode()).hexdigest()):
            result=omit_offline_fixture_link_buffers(text)
        no_queue,original=result.split("else")
        self.assertIn("(gBattleTypeFlags & ~BATTLE_TYPE_IS_MASTER) == testFlags",no_queue)
        self.assertIn("TRAINER_BATTLE_PARAM.opponentA == TRAINER_XGBA_KIM",no_queue)
        self.assertIn("!gReceivedRemoteLinkPlayers && !gWirelessCommType",no_queue)
        self.assertIn("gLinkBattleRecvBuffer = NULL",no_queue)
        self.assertEqual(2,original.count("AllocZeroed(BATTLE_BUFFER_LINK_SIZE)"))

    def test_native_lz_overlapping_copy_and_limits(self):
        packet=bytes((16,6,0,0,0x20,0x12,0x34,0x10,1))
        self.assertEqual(gba_lz(packet,0,6),bytes((0x12,0x34))*3)
        for invalid in (packet[:-1], packet[:-1]+bytes([12])):
            with self.assertRaises(ValueError):
                gba_lz(invalid,0,6)


class NativeCompoundSeekTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from unittest.mock import patch
        from hashlib import sha256
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow for native frame comparison")
        self.image=Image
        import xgba_compound_battle_compare as target
        self.target=target
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.front=b"fixture only" * 344  # 4,128 bytes
        self.digest=sha256(self.front).hexdigest()
        digest_patch=patch.dict(target.PAGE_DIGESTS,{"front.01":self.digest})
        digest_patch.start()
        self.addCleanup(digest_patch.stop)

    def make_fixture(self,name,offset,color,count=2):
        import json
        d=self.root/name
        d.mkdir()
        with (d/"packed.bin").open("wb") as target:
            target.seek(offset)
            target.write(self.front)
        (d/"runtime-sidecar.json").write_text(json.dumps({
            "source_identity":{"id":"test","sha256":"1"*64},"data_file":"packed.bin",
            "resources":[dict(id=self.target.PAGE,offset=offset,length=4128,sha256=self.digest)]}))
        (d/"run.log").write_text(
            f"PASS_XGBA_COMPOUND_FRONT_SEEK id={self.target.PAGE} offset={offset} size=4128 "
            "complete_guest_reads_since_preflight=2 exact_oam=1\n"
            "PASS_XGBA_COMPOUND_BATTLE preview=1 clip=0:1\n"
            "cold PASS_XGBA_TRE_COLD_CONTINUE\n")
        for i in range(count):
            self.image.new("RGB",(240,160),color).save(d/f"rocket-record-{i:04}.png")
        return d

    def test_far_range_and_identical_native_pixels(self):
        n=self.make_fixture("near",33*1024*1024,(0,0,0))
        f=self.make_fixture("far",self.target.FAR,(0,0,0))
        self.assertIn("exact_lcd_frames=2",self.target.compare(n,f))

    def test_different_pixels_refuse_claim(self):
        n=self.make_fixture("near",33*1024*1024,(0,0,0))
        f=self.make_fixture("far",self.target.FAR,(0,0,1))
        with self.assertRaisesRegex(ValueError,r"2 native LCD frames differ"):
            self.target.compare(n,f)

    def test_extra_frames_refuse_claim(self):
        n=self.make_fixture("near",33*1024*1024,(0,0,0))
        f=self.make_fixture("far",self.target.FAR,(0,0,0),count=3)
        with self.assertRaisesRegex(ValueError,"Missing or extra"):
            self.target.compare(n,f)
