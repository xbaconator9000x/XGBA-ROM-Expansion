"""Host orchestration tests. Synthetic witnesses here do not replace native acceptance."""
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1] / "tools"))
import xgba_expansion_flash_acceptance as flash


def fake_image():
    binary = bytearray(b"\xff" * flash.SAVE_BYTES)
    for i in range(14):
        base = i * flash.SECTOR_BYTES
        binary[base + 0xFF8:base + 0xFFC] = flash.SECTOR_SIGNATURE
    return bytes(binary)


def fake_log(phase, *, x=11, external=True):
    start = {"write": (5,0,1,1,0), "continue": (3,1,0,0,0),
             "corrupt": (6,2,0,0,0)}[phase]
    values = (0x58464C31,*start,10,0,9,x,1,1,42,3,
              int(phase=="write"),int(phase=="continue"))
    log = "RHH_FLASH_WITNESS phase=" + phase + " " + " ".join(f"{v:08x}" for v in values)
    if phase=="continue" and external:
        log += "\nRHH_FLASH_RESOURCE id=rhh.m.000a.00 reads=1"
        log += "\nRHH_FLASH_RESOURCE id=rhh.p.000a.00 reads=1"
    return SimpleNamespace(stdout=log)


class HostFlashAcceptance(unittest.TestCase):
    def test_only_sector_checksums_are_corrupted(self):
        valid=fake_image()
        invalid=flash.invalid_checksums(valid)
        self.assertEqual([i for i,b in enumerate(valid) if b!=invalid[i]],
                         [i*4096+0xFF6 for i in range(14)])
        with self.assertRaises(AssertionError):
            flash.invalid_checksums(bytes(flash.SAVE_BYTES))

    def test_three_phases_keep_saves_private_and_require_restored_identity(self):
        for enabled in (True,False):
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as tmp:
                calls=[]
                def execute(phase,path):
                    calls.append((phase,path))
                    if phase=="write":
                        self.assertFalse(path.exists())
                        path.write_bytes(fake_image())
                    elif phase=="continue":
                        self.assertEqual(path.read_bytes(),fake_image())
                    else:
                        self.assertEqual(path.read_bytes(),flash.invalid_checksums(fake_image()))
                    return fake_log(phase,external=enabled)
                _, report=flash.prove_phases(execute,Path(tmp),enabled=enabled)
                self.assertEqual([p for p,_ in calls],["write","continue","corrupt"])
                self.assertEqual(calls[0][1],calls[1][1])
                self.assertNotEqual(calls[0][1],calls[2][1])
                self.assertEqual(report["cold_position"],[11,1])
                self.assertEqual(report["corrupt_refused_unchanged"],True)
                self.assertEqual(list(Path(tmp).iterdir()),[])

    def test_bad_cold_coordinate_provider_or_file_mutation_fail(self):
        for failure in ("coordinate","provider","mutated"):
            with (self.subTest(failure=failure), tempfile.TemporaryDirectory() as tmp,
                  self.assertRaises(AssertionError)):
                def execute(phase,path):
                    if phase=="write":path.write_bytes(fake_image())
                    if failure=="mutated" and phase=="continue":path.write_bytes(bytes(flash.SAVE_BYTES))
                    return fake_log(phase,x=12 if phase=="continue" and failure=="coordinate" else 11,
                                    external=failure!="provider")
                flash.prove_phases(execute,Path(tmp),enabled=True)

    def test_duplicates_and_unfinished_write_rejected(self):
        valid=fake_log("write").stdout
        for msg in (valid+"\n"+valid,valid.replace("00000005","00000004",1)):
            with self.assertRaises(AssertionError):
                flash.witness(msg,"write")

    def test_flag_hash_must_match_and_only_hashes_are_reported(self):
        for phase in ("write","continue"):
            with self.assertRaises(AssertionError):
                flash.witness(fake_log(phase).stdout.replace("0000002a 00000003","0000002a 00000000"),phase)
        with tempfile.TemporaryDirectory() as tmp:
            def execute(phase,path):
                if phase=="write":path.write_bytes(fake_image())
                log=fake_log(phase).stdout
                if phase=="continue":
                    log=log.replace("0000002a 00000003","0000002a 00000004")
                return SimpleNamespace(stdout=log)
            with self.assertRaisesRegex(AssertionError,"changed"):
                flash.prove_phases(execute,Path(tmp),enabled=False)
        with tempfile.TemporaryDirectory() as tmp:
            def execute(phase,path):
                if phase=="write":path.write_bytes(fake_image())
                return fake_log(phase,external=False)
            _,report=flash.prove_phases(execute,Path(tmp),enabled=False)
            self.assertRegex(report["flash_sha256"],r"^[0-9a-f]{64}$")
            self.assertEqual(report["cold_field_flags"],"00000003")

    def test_compiled_corrupt_native_gate_counts_only_the_boot_probe(self):
        import subprocess
        root = Path(__file__).resolve().parents[1]
        guest = (root / "integration/mgba/xgba_expansion_native.h").read_text()
        name = "static int xgba_expansion_corrupt_flash_refused("
        start = guest.index(name)
        end = guest.index("\n}\n", start) + 3
        test = """
#include <assert.h>
#include <stdint.h>
struct XgbaGbaDevice { unsigned successful_reads, failed_reads; };
struct ExtraResourceFile { unsigned complete_reads; };
struct ResourceFile {
    unsigned lookups, reads, extra_count;
    struct ExtraResourceFile *extra;
};
""" + guest[start:end] + """
int main(void) {
    uint32_t v[16] = { [1] = 6, [2] = 2 };
    struct XgbaGbaDevice device = {0};
    struct ExtraResourceFile pages[1] = {{0}};
    struct ResourceFile resource = { .extra_count = 1, .extra = pages };
    assert(xgba_expansion_corrupt_flash_refused(v, &device, &resource, 0));
    assert(!xgba_expansion_corrupt_flash_refused(v, &device, &resource, 1));
    device.successful_reads = resource.lookups = resource.reads = 1;
    assert(xgba_expansion_corrupt_flash_refused(v, &device, &resource, 1));
    assert(!xgba_expansion_corrupt_flash_refused(v, &device, &resource, 0));
    pages[0].complete_reads = 1;
    assert(!xgba_expansion_corrupt_flash_refused(v, &device, &resource, 1));
    pages[0].complete_reads = 0;
    device.successful_reads++;
    assert(!xgba_expansion_corrupt_flash_refused(v, &device, &resource, 1));
    device.successful_reads--;
    device.failed_reads = 1;
    assert(!xgba_expansion_corrupt_flash_refused(v, &device, &resource, 1));
    device.failed_reads = 0;
    v[2] = 0;
    assert(!xgba_expansion_corrupt_flash_refused(v, &device, &resource, 1));
    v[2] = 2;
    unsigned forbidden_fields[] = {3, 4, 14, 15};
    for (unsigned i = 0; i < sizeof(forbidden_fields) / sizeof(*forbidden_fields); ++i) {
        v[forbidden_fields[i]] = 1;
        assert(!xgba_expansion_corrupt_flash_refused(v, &device, &resource, 1));
        v[forbidden_fields[i]] = 0;
    }
    assert(xgba_expansion_corrupt_flash_refused(v, &device, &resource, 1));
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "corrupt.c"
            executable = Path(tmp) / "corrupt"
            source.write_text(test)
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                            str(source), "-o", str(executable)], check=True)
            subprocess.run([str(executable)], check=True)
