"""Compile the production header-size gate; run with the RHH decoder during native sweeps."""
from pathlib import Path
import os, subprocess, tempfile, unittest

ROOT=Path(__file__).resolve().parents[1]


class CapacitySizeTest(unittest.TestCase):
    def test_bounded_exact_header_sizes(self):
        text=(ROOT/"integration/expansion/xgba_expansion_fieldmap.inc").read_text()
        fn=text[text.index("static u32 XgbaExpansionSecondarySize"):].split("\n}\n",1)[0]+"\n}\n"
        source=r'''
#include <stdint.h>
#include <assert.h>
typedef uint8_t u8;
typedef uint32_t u32;
enum { BASE_ONLY=1, ENCODE_BOTH_DELTA_SYMS=6 };
/* Equivalent first-u32 portions of the pinned RHH CompressionHeader API. */
static u32 GetDecompressedDataSize(const u32 *p)
{
    if ((*p&15)==0) return *p>>8;
    return ((*p>>4)&0x3fff)*4;
}
''' +fn+ r'''
int main(void)
{
    const u32 lz=0x0013E010u;
    const u32 stock=0x0E644F81u;
    const u32 zero=0x00000010u, tooLarge=0x00402010u, notTileImage=0x00010008u;
    const u32 partial=0x0013E110u, frameContainer=0x00000007u, full=0x00400010u;
    assert(XgbaExpansionSecondarySize(&lz,16384)==5088);
    assert(XgbaExpansionSecondarySize(&stock,16384)==5088);
    assert(XgbaExpansionSecondarySize(&stock,5088)==5088);
    assert(XgbaExpansionSecondarySize(&stock,5087)==0);
    assert(XgbaExpansionSecondarySize(&full,16384)==16384);
    assert(XgbaExpansionSecondarySize(&zero,16384)==0);
    assert(XgbaExpansionSecondarySize(&tooLarge,16384)==0);
    assert(XgbaExpansionSecondarySize(&notTileImage,16384)==0);
    assert(XgbaExpansionSecondarySize(&partial,16384)==0);
    assert(XgbaExpansionSecondarySize(&frameContainer,16384)==0);
    return 0;
}'''
        with tempfile.TemporaryDirectory() as td:
            c=Path(td)/"size.c";binary=Path(td)/"size"
            c.write_text(source)
            subprocess.run([os.getenv("CC","cc"),"-std=c99","-Werror","-Wall",str(c),"-o",str(binary)],check=True)
            subprocess.run([str(binary)],check=True)


if __name__=="__main__":unittest.main()
