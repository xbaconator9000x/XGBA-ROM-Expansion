import os
from pathlib import Path
import unittest

from xgba_tardis_d_direct_hns import BASE, digest, script
from xgba_tardis_johto_opening_choreography import build_scene, install, FREE

DOC=(Path(__file__).resolve().parents[1]/"docs/resident-travel-checkpoints/D-dialogue-2026-12-26.json").read_bytes()


class NativeChoreography(unittest.TestCase):
    def test_native_commands_and_dialogue_boundaries(self):
        event=build_scene(DOC)
        self.assertIn('\\t.string "The name\'s D.',event.replace("\t","\\t"))
        self.assertLess(event.index('msgbox XgbaProfessor_Text_Greeting,'),
                        event.index('applymovement OBJ_EVENT_ID_PLAYER, XgbaProfessor_PlayerFaceD'))
        self.assertLess(event.index('applymovement OBJ_EVENT_ID_PLAYER, XgbaProfessor_PlayerFaceD'),
                        event.index('msgbox XgbaProfessor_Text_GreetingContinue,'))
        self.assertLess(event.index('msgbox XgbaProfessor_Text_Box,'),
                        event.index('applymovement OBJ_EVENT_ID_PLAYER, XgbaProfessor_PlayerSurprise'))
        self.assertLess(event.index('applymovement OBJ_EVENT_ID_PLAYER, XgbaProfessor_PlayerSurprise'),
                        event.index('msgbox XgbaProfessor_Text_BoxContinue,'))
        self.assertIn('.string "You!$"',event)
        self.assertIn('.string "the fu-past?$"',event)
        code, labels=script(BASE+FREE,event)
        at=labels["XgbaProfessor_PlayerFaceD"]-(BASE+FREE)
        self.assertEqual(code[at:at+2],bytes.fromhex("03fe"))
        at=labels["XgbaProfessor_PlayerSurprise"]-(BASE+FREE)
        self.assertEqual(code[at:at+4],bytes.fromhex("564703fe"))

    def test_reject_wrong_inputs(self):
        with self.assertRaises(ValueError):build_scene(b'{}')
        with self.assertRaises(ValueError):install(b'',DOC)

    @unittest.skipUnless(os.getenv("XGBA_OPENING_R81"),"owner-local exact cartridge needed")
    def test_exact_relocation(self):
        raw=Path(os.environ["XGBA_OPENING_R81"]).read_bytes()
        result=install(raw,DOC)
        self.assertEqual(digest(result),"4e7b3afe3997105eae9c6577f6081f08452be1253709be209026bf8fe5871c25")
        self.assertEqual(raw[:0x1ff0888],result[:0x1ff0888])

if __name__=="__main__":unittest.main()
