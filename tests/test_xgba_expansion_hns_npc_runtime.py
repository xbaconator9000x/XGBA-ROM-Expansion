from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import unittest


class HnsNpcRuntimeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "C compiler unavailable")
    def test_only_exact_pointer_is_relocated_and_source_identity_is_required(self):
        header=Path(__file__).resolve().parents[1]/"integration/expansion/xgba_hns_npc_runtime.h"
        src=r'''
#include <assert.h>
#include <string.h>
#include "HEADER"
int main(void) {
    unsigned char valid[XGBA_HNS_EVENT_PAGE] = {
        'X','4','8','N',1,2,0,4,7,39,0,22,0,0x96,1,
        0x19,5,0x39,0,0xe6,8,0x39,0,9,0,4,0,0,0,0,0,0,
        0x0f,0,0xe6,8,0x39,8,9,2,2,0x44,0x23,0xfc,0xff,
    };
    unsigned char test[sizeof(valid)];
    memcpy(test,valid,sizeof(test));
    assert(XgbaHnsRelocateNpc(test,sizeof(test),0x02020040u));
    assert(XgbaHnsLe32(test+34)==0x02020040u);
    for (unsigned i=0;i<sizeof(test);i++)
        if (i<34 || i>=38) assert(test[i]==valid[i]);
    memcpy(test,valid,sizeof(test)); test[5]=1;
    assert(!XgbaHnsRelocateNpc(test,sizeof(test),0x02020040u));
    memcpy(test,valid,sizeof(test)); test[38]=0x99;
    assert(!XgbaHnsRelocateNpc(test,sizeof(test),0x02020040u));
    memcpy(test,valid,sizeof(test)); test[42]=0xff;
    assert(!XgbaHnsRelocateNpc(test,sizeof(test),0x02020040u));
    assert(!XgbaHnsRelocateNpc(valid,sizeof(valid),0x0203ffffu));
    assert(!XgbaHnsRelocateNpc(valid,sizeof(valid)-1,0x02020040u));
}
'''.replace("HEADER",header.as_posix())
        with TemporaryDirectory() as d:
            p=Path(d)/"npc.c"; p.write_text(src)
            out=Path(d)/"npc"
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror",str(p),"-o",str(out)],check=True)
            subprocess.run([str(out)],check=True)
