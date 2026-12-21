"""Source-only ABI assessment tests using synthetic trees; no upstream is built."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import xgba_expansion_abi_assessment as abi


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def pret_tree(root, complete=False):
    write(root, "Makefile", "FILE_NAME := pokefirered\nGAME_VERSION ?= FIRERED\n")
    write(root, "include/global.h", "")
    write(root, "include/malloc.h", "#define HEAP_SIZE 0x1C000\nextern u8 gHeap[HEAP_SIZE];\n")
    write(root, "src/main.c", "void AgbMain(void)\n{\n    InitHeap(gHeap, HEAP_SIZE);\n}\n")
    if complete:
        by_file = {}
        for _, rel, text, _ in abi.ANCHORS:
            by_file.setdefault(rel, []).append(text)
        by_file["src/main.c"].append("")
        for rel, parts in by_file.items():
            write(root, rel, "\n".join(parts) + "\n")


class AbiAssessment(unittest.TestCase):
    def test_missing_source_is_unverified_for_both(self):
        report = abi.assess(None, None, "firered")
        for key in ("pret_pokefirered", "cfru"):
            self.assertEqual(report[key]["status"], "unverified")
            self.assertTrue(report[key]["evidence"])
            self.assertTrue(report[key]["required_adaptations"])
        self.assertFalse(report["scope"]["physical_hardware_verified"])

    def test_pret_missing_anchors_is_incompatible_with_adaptations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pret_tree(root)
            report = abi.assess(root, root, "firered")
            self.assertEqual(report["pret_pokefirered"]["status"], "incompatible")
            self.assertTrue(report["pret_pokefirered"]["required_abi_adaptations"])
            self.assertEqual(report["cfru"]["status"], "unverified")

    def test_complete_anchors_are_compatible_only_for_matching_engine(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pret_tree(root, complete=True)
            self.assertEqual(abi.assess_one(root, "pret_pokefirered", "firered")["status"],
                             "compatible")
            self.assertEqual(abi.assess_one(root, "cfru", "firered")["status"], "unverified")

    def test_small_heap_is_incompatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pret_tree(root, complete=True)
            write(root, "include/malloc.h", "#define HEAP_SIZE 0x4000\nextern u8 gHeap[HEAP_SIZE];\n")
            self.assertEqual(abi.assess_one(root, "pret_pokefirered", "firered")["status"],
                             "incompatible")

    def test_rhh_expansion_is_never_pret_or_cfru(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pret_tree(root, complete=True)
            write(root, "include/config/battle.h", "")
            report = abi.assess(root, root, "firered")
            self.assertEqual(report["pret_pokefirered"]["status"], "unverified")
            self.assertFalse(report["pret_pokefirered"]["source_identified"])

    def test_cfru_identified_without_source_hooks_is_incompatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "offsets.ini", "")
            write(root, "make.py", "")
            write(root, "src/x.c", "")
            result = abi.assess_one(root, "cfru", "firered")
            self.assertEqual(result["status"], "incompatible")
            self.assertIn(abi.CFRU_EXTRA[0], result["required_abi_adaptations"])

    def test_cli_writes_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.json"
            self.assertEqual(abi.main(["--source", tmp + "/missing", "--target", "emerald",
                                       "--output", str(out)]), 0)
            data = json.loads(out.read_text())
            self.assertEqual(data["pret_pokefirered"]["status"], "unverified")
            self.assertEqual(data["cfru"]["status"], "unverified")


if __name__ == "__main__":
    unittest.main()
